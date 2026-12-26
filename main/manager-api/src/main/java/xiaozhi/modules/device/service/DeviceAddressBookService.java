package xiaozhi.modules.device.service;

import java.util.List;
import java.util.Map;

import xiaozhi.modules.device.entity.DeviceAddressBookEntity;

public interface DeviceAddressBookService {

    /**
     * Get the address book of a device
     */
    List<DeviceAddressBookEntity> getAddressBookList(String macAddress);

    /**
     * Get the address books of all devices (for the global cache)
     */
    Map<String, Map<String, String>> getAllAddressBooks();

    /**
     * Update the alias
     */
    void updateAlias(String macAddress, String targetMac, String alias);

    /**
     * Update the permission
     */
    void updatePermission(String macAddress, String targetMac, Boolean hasPermission);

    /**
     * Add or update an address book record
     */
    void saveOrUpdate(String macAddress, String targetMac, String alias, Boolean hasPermission);

    /**
     * Refresh the address book cache
     */
    void refreshCache();

    /**
     * Start a call by nickname
     * @param callerMac MAC address of the caller
     * @param nickname Nickname of the called device
     * @param isAnswer Whether this is an answer (skips the permission check)
     */
    Map<String, Object> callByNickname(String callerMac, String nickname, boolean isAnswer);

    /**
     * Delete all address book records related to several devices
     */
    void deleteByMacAddresses(List<String> macAddresses);
}