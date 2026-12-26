package xiaozhi.modules.sys.service;


import java.util.function.Consumer;

/**
 * Helper for system users that avoids a circular dependency with the user module
 * For example, users need all their devices, and devices need the username of each device
 * @author zjy
 * @since 2025-4-2
 */
public interface SysUserUtilService {
    /**
     * Set the username
     * @param userId User ID
     * @param setter Setter method
     */
    void assignUsername( Long userId, Consumer<String> setter);
}
