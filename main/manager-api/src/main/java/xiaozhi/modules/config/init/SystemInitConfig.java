package xiaozhi.modules.config.init;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.DependsOn;

import jakarta.annotation.PostConstruct;
import xiaozhi.common.constant.Constant;
import xiaozhi.common.redis.RedisKeys;
import xiaozhi.common.redis.RedisUtils;
import xiaozhi.modules.config.service.ConfigService;
import xiaozhi.modules.device.service.DeviceAddressBookService;
import xiaozhi.modules.sys.service.SysParamsService;

@Configuration
@DependsOn("liquibase")
public class SystemInitConfig {

    @Autowired
    private SysParamsService sysParamsService;

    @Autowired
    private ConfigService configService;

    @Autowired
    private RedisUtils redisUtils;

    @Autowired
    private DeviceAddressBookService deviceAddressBookService;

    @PostConstruct
    public void init() {
        // Check the version number
        String redisVersion = (String) redisUtils.get(RedisKeys.getVersionKey());
        if (!Constant.CACHE_VERSION.equals(redisVersion)) {
            // If the version is different, clear Redis
            redisUtils.emptyAll();
            // Store the new version number
            redisUtils.set(RedisKeys.getVersionKey(), Constant.CACHE_VERSION);
        }

        sysParamsService.initServerSecret();
        configService.getConfig(false);

        // Initialize the cache of the device address book
        deviceAddressBookService.refreshCache();
    }
}