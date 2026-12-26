package xiaozhi.modules.device.service.impl;

import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

import org.apache.commons.lang3.StringUtils;
import org.springframework.context.annotation.Lazy;
import org.springframework.stereotype.Service;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;

import cn.hutool.json.JSONUtil;
import xiaozhi.common.constant.Constant;
import xiaozhi.common.redis.RedisKeys;
import xiaozhi.common.redis.RedisUtils;
import xiaozhi.modules.device.dao.DeviceAddressBookDao;
import xiaozhi.modules.device.entity.DeviceAddressBookEntity;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.service.DeviceAddressBookService;
import xiaozhi.modules.device.service.DeviceService;
import xiaozhi.modules.sys.service.SysParamsService;

@Service
public class DeviceAddressBookServiceImpl implements DeviceAddressBookService {

    private final DeviceAddressBookDao deviceAddressBookDao;
    private final RedisUtils redisUtils;
    private final DeviceService deviceService;
    private final SysParamsService sysParamsService;

    public DeviceAddressBookServiceImpl(DeviceAddressBookDao deviceAddressBookDao, RedisUtils redisUtils,
            @Lazy DeviceService deviceService, SysParamsService sysParamsService) {
        this.deviceAddressBookDao = deviceAddressBookDao;
        this.redisUtils = redisUtils;
        this.deviceService = deviceService;
        this.sysParamsService = sysParamsService;
    }

    @Override
    public List<DeviceAddressBookEntity> getAddressBookList(String macAddress) {
        List<DeviceAddressBookEntity> rows = assignUniqueAliases(deviceAddressBookDao.getAddressBookList(macAddress));
        // The names have been worked out in a fixed order. The frontend wants the most recently changed records
        // first, so restore that order
        rows.sort(Comparator
                .comparing(DeviceAddressBookEntity::getUpdateDate, Comparator.nullsLast(Comparator.reverseOrder())));
        return rows;
    }

    @Override
    @SuppressWarnings("unchecked")
    public Map<String, Map<String, String>> getAllAddressBooks() {
        Object cached = redisUtils.get(RedisKeys.getAddressBookKey());
        if (cached != null) {
            return (Map<String, Map<String, String>>) cached;
        }
        refreshCache();
        return (Map<String, Map<String, String>>) redisUtils.get(RedisKeys.getAddressBookKey());
    }

    @Override
    public Map<String, Object> callByNickname(String callerMac, String nickname, boolean isAnswer) {
        Map<String, Map<String, String>> allBooks = getAllAddressBooks();

        if (isAnswer) {
            return postToMqtt("/api/call/accept", Map.of("mac", callerMac), "Answering");
        }

        // Outgoing call
        Map<String, String> callerBook = allBooks.get(bookKey(callerMac));
        if (callerBook == null) {
            return errorResult("No device with the name '" + nickname + "' was found");
        }
        String targetMacWithPerm = callerBook.get(nickname);
        if (targetMacWithPerm == null) {
            return errorResult("No device with the name '" + nickname + "' was found");
        }
        String[] parts = targetMacWithPerm.split("\\|");
        String targetMac = parts[0];
        boolean hasPermission = parts.length > 1 && "1".equals(parts[1]);

        if (!hasPermission) {
            return errorResult("The call failed: you do not have permission to call this device");
        }

        // Find out what the target device calls the caller
        Map<String, String> targetBook = allBooks.get(bookKey(targetMac));
        String callerNickname = null;
        if (targetBook != null) {
            callerNickname = targetBook.get(bookKey(callerMac));
        }
        if (StringUtils.isBlank(callerNickname)) {
            // The display name of the caller is the name of the caller's own device in the device table, not the
            // name of the target.
            // The name that the target gave the caller was already looked up in targetBook above.
            // The product treats this like caller ID, so the address book rule of not copying the other side's
            // private names does not apply here.
            // This endpoint has no logged-in user, so the lookup that checks the owner would return nothing. Only
            // the lookup without the owner check works
            DeviceEntity callerDevice = deviceService.getDeviceByMacAddress(callerMac);
            if (callerDevice != null) {
                callerNickname = callerDevice.getAlias();
            }
            if (StringUtils.isBlank(callerNickname)) {
                callerNickname = formatMacAsDeviceName(callerMac);
            }
        }

        return postToMqtt("/api/call/request",
                Map.of("caller_mac", callerMac, "target_mac", targetMac, "caller_nickname", callerNickname),
                "Calling");
    }

    @Override
    public void refreshCache() {
        Map<String, Map<String, String>> result = new HashMap<>();
        List<DeviceAddressBookEntity> allRecords = assignUniqueAliases(deviceAddressBookDao.selectList(null));
        Map<String, String> reverseMap = new HashMap<>();

        for (DeviceAddressBookEntity entity : allRecords) {
            String macA = bookKey(entity.getMacAddress());
            String macB = bookKey(entity.getTargetMac());

            // Build the forward mapping, from A to B: nickname -> macB|permission
            Map<String, String> book = result.computeIfAbsent(macA, k -> new HashMap<>());
            String permStr = (Boolean.TRUE.equals(entity.getHasPermission())) ? "1" : "0";
            book.put(entity.getAlias(), macB + "|" + permStr);

            // Build the reverse records, used to find what B calls A. They use the same deduplicated name, so that
            // both sides match
            reverseMap.put(macB + ":" + macA, entity.getAlias());
        }

        // Build the reverse mapping, from B to A: macA -> nickname
        for (DeviceAddressBookEntity entity : allRecords) {
            String macA = bookKey(entity.getMacAddress());
            String macB = bookKey(entity.getTargetMac());
            String aliasBtoA = reverseMap.get(macA + ":" + macB);
            if (aliasBtoA != null && !aliasBtoA.isEmpty()) {
                result.computeIfAbsent(macB, k -> new HashMap<>());
                result.get(macB).put(macA, aliasBtoA);
            }
        }

        redisUtils.set(RedisKeys.getAddressBookKey(), result);
    }

    /**
     * Work out a unique name for each row. Returns a new sorted list with the alias filled in
     *
     * Within one address book, the nickname is the index. With duplicates, the later one overwrites the earlier
     * one, and a call by nickname reaches the wrong device.
     * The database does contain duplicates: names made from the end of the MAC address, used for empty aliases,
     * have only 256 possible values, so a dozen unnamed entries in one address book can already collide. Both the
     * display and the calls must use this list. Otherwise the name in the frontend differs from the name used for
     * calls, and calling the displayed name reaches nobody.
     * The list passed in is not changed: it comes straight from the DAO, and the caller still needs its order
     */
    private List<DeviceAddressBookEntity> assignUniqueAliases(List<DeviceAddressBookEntity> rows) {
        // The order decides who keeps the original name, and selectList has no ORDER BY, so its order is not
        // guaranteed.
        // Sort once, so that the same data always gives the same result and the cache does not flip back and
        // forth.
        // Sort by the normalized address, so that all spellings of the same owner in the database end up together.
        // The next two comparators then decide the order. target_mac cannot repeat within one address book (it is
        // in the primary key), so these three keys fix the order completely, and it never falls back to the order
        // of the database
        List<DeviceAddressBookEntity> ordered = new ArrayList<>(rows);
        ordered.sort(Comparator
                .comparing((DeviceAddressBookEntity row) -> bookKey(row.getMacAddress()),
                        Comparator.nullsFirst(Comparator.naturalOrder()))
                // The permission comes before the address: if names collide, the device that allows my calls keeps
                // the original name.
                // After the address it would have no effect, because two different addresses already decide the
                // order.
                // The entry without permission would then keep the original name, and a call to the name shown in
                // the frontend would reach it.
                // The page would only report missing permission, however often the user tries
                .thenComparing(DeviceAddressBookEntity::getHasPermission,
                        Comparator.nullsLast(Comparator.reverseOrder()))
                .thenComparing(DeviceAddressBookEntity::getTargetMac, Comparator.nullsFirst(Comparator.naturalOrder())));

        Map<String, Set<String>> takenByOwner = new HashMap<>();
        for (DeviceAddressBookEntity row : ordered) {
            // The alias is empty by default when the table is created. It stays empty if the user gives no name,
            // so this is normal and not an error.
            // Use a name made from the end of the MAC address instead. If the record were skipped, the endpoint
            // would still report success, but the other side could never call back
            String alias = StringUtils.isBlank(row.getAlias())
                    ? formatMacAsDeviceName(row.getTargetMac())
                    : row.getAlias();

            // Add suffixes the same way as generateUniqueAlias, so that there is only one naming rule
            Set<String> taken = takenByOwner.computeIfAbsent(bookKey(row.getMacAddress()), k -> new HashSet<>());
            String uniqueAlias = alias;
            int suffix = 1;
            while (taken.contains(uniqueAlias)) {
                uniqueAlias = alias + suffix++;
            }
            taken.add(uniqueAlias);
            row.setAlias(uniqueAlias);
        }
        return ordered;
    }

    @Override
    public void updateAlias(String macAddress, String targetMac, String alias) {
        String finalAlias = generateUniqueAlias(macAddress, targetMac, alias);
        deviceAddressBookDao.updateAlias(macAddress, targetMac, finalAlias);
        refreshCache();
    }

    @Override
    public void updatePermission(String macAddress, String targetMac, Boolean hasPermission) {
        deviceAddressBookDao.updatePermission(macAddress, targetMac, hasPermission);
        refreshCache();
    }

    @Override
    public void saveOrUpdate(String macAddress, String targetMac, String alias, Boolean hasPermission) {
        QueryWrapper<DeviceAddressBookEntity> wrapper = new QueryWrapper<>();
        wrapper.eq("mac_address", macAddress).eq("target_mac", targetMac);
        DeviceAddressBookEntity record = deviceAddressBookDao.selectOne(wrapper);
        if (record == null) {
            DeviceAddressBookEntity entity = new DeviceAddressBookEntity();
            entity.setMacAddress(macAddress);
            entity.setTargetMac(targetMac);
            // If the caller gave no name, use the name made from the end of the MAC address. The name that the
            // other side gave its device in the console is private.
            // Copying it into the caller's address book would leak it, so names of other people's devices are
            // never read from the device table
            if (StringUtils.isBlank(alias)) {
                // Only use the name from the device table for one's own device, because that name belongs to the
                // caller anyway
                if (isOwnDevice(macAddress, targetMac)) {
                    // Use the lookup that checks the owner. The device table can have two rows for the same MAC
                    // address that differ only in case.
                    // A lookup that allows only one row then throws TooManyResultsException and breaks the whole
                    // save endpoint. Taking the first row by id avoids the error
                    DeviceEntity ownDevice = deviceService.getOwnedDeviceByMacAddress(macAddress);
                    if (ownDevice != null && StringUtils.isNotBlank(ownDevice.getAlias())) {
                        alias = ownDevice.getAlias();
                    }
                }
                // The device is registered, but the user never named it. The alias is null when the row is
                // created, so this is normal and not an error. If null were stored here, the cache refresh would
                // skip the whole record. The endpoint would still report success, but the other side could never
                // call back
                if (StringUtils.isBlank(alias)) {
                    alias = formatMacAsDeviceName(targetMac);
                }
            }
            // Check for duplicate names
            alias = generateUniqueAlias(macAddress, targetMac, alias);
            entity.setAlias(alias);
            entity.setHasPermission(hasPermission);
            deviceAddressBookDao.insertAddressBook(entity);
        } else {
            if (alias != null) {
                updateAlias(macAddress, targetMac, alias);
            }
            if (hasPermission != null) {
                deviceAddressBookDao.updatePermission(macAddress, targetMac, hasPermission);
            }
        }
        refreshCache();
    }

    @Override
    public void deleteByMacAddresses(List<String> macAddresses) {
        if (macAddresses == null || macAddresses.isEmpty()) {
            return;
        }
        deviceAddressBookDao.deleteByMacAddresses(macAddresses);
        refreshCache();
    }

    private Map<String, Object> errorResult(String message) {
        Map<String, Object> result = new HashMap<>();
        result.put("status", "error");
        result.put("message", message);
        return result;
    }

    private Map<String, Object> postToMqtt(String path, Map<String, Object> body, String action) {
        Map<String, Object> result = new HashMap<>();
        result.put("status", "error");

        String mqttGatewayUrl = sysParamsService.getValue("server.mqtt_manager_api", true);
        String mqttSignatureKey = sysParamsService.getValue(Constant.SERVER_MQTT_SECRET, true);

        if (StringUtils.isBlank(mqttGatewayUrl) || "null".equals(mqttGatewayUrl)
                || MqttGatewayAuthorization.isMissingSignatureKey(mqttSignatureKey)) {
            result.put("message", action + " failed: the gateway is not configured");
            return result;
        }

        try {
            String url = "http://" + mqttGatewayUrl + path;
            String response = MqttGatewayAuthorization.postJson(
                    url,
                    JSONUtil.toJsonStr(body),
                    mqttSignatureKey,
                    Instant.now(),
                    5000);

            if (StringUtils.isNotBlank(response)) {
                Map<String, Object> gwResult = JSONUtil.parseObj(response);
                result.put("status", gwResult.get("status"));
                result.put("message", gwResult.get("message"));
            }
            return result;
        } catch (Exception e) {
            result.put("message", action + " failed. Try again later");
            return result;
        }
    }

    /**
     * Address key of the owner in the address book
     *
     * <p>
     * Writing the cache, reading the cache, and working out the names all group by this key, so all three must use
     * the same value. If one of them skipped the normalization, two rows of the same owner would count as two
     * owners. Both would get the same name, and in the same address book the later one would overwrite the earlier
     * one, so a device would vanish from the cache.
     * Such data can exist in the database: the table uses utf8mb4_0900_ai_ci, and the primary key (mac_address,
     * target_mac) ignores case, so two rows whose owner differs only in case but whose target differs do not
     * collide
     */
    private static String bookKey(String macAddress) {
        return macAddress == null ? null : macAddress.toLowerCase();
    }

    /**
     * Whether the target device belongs to the caller
     *
     * <p>
     * MAC addresses are not case sensitive. Normalize with the address book key before comparing, as everywhere
     * else
     */
    private static boolean isOwnDevice(String macAddress, String targetMac) {
        return bookKey(macAddress) != null && bookKey(macAddress).equals(bookKey(targetMac));
    }

    private String formatMacAsDeviceName(String mac) {
        if (StringUtils.isBlank(mac) || mac.length() < 2) {
            return mac;
        }
        // MAC addresses are not case sensitive, and the database is written and queried with lowercase values.
        // Use lowercase here as well. Otherwise the same address would get two different names on two code paths,
        // and the name shown in the console could not be called
        String lastTwo = mac.substring(mac.length() - 2).toLowerCase();
        return "Device ending in " + lastTwo;
    }

    private String generateUniqueAlias(String macAddress, String targetMac, String alias) {
        QueryWrapper<DeviceAddressBookEntity> wrapper = new QueryWrapper<>();
        wrapper.eq("mac_address", macAddress);
        List<DeviceAddressBookEntity> existing = deviceAddressBookDao.selectList(wrapper);
        List<String> existNames = existing.stream()
                .map(DeviceAddressBookEntity::getAlias)
                .filter(a -> a != null && !a.isEmpty())
                .collect(Collectors.toList());
        if (!existNames.contains(alias)) {
            return alias;
        }
        int suffix = 1;
        String newAlias;
        while (existNames.contains(newAlias = alias + suffix)) {
            suffix++;
        }
        return newAlias;
    }
}
