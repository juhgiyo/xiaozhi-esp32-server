package xiaozhi.modules.device.service;

import java.util.Date;
import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.device.dto.DeviceManualAddDTO;
import xiaozhi.modules.device.dto.DevicePageUserDTO;
import xiaozhi.modules.device.dto.DeviceReportReqDTO;
import xiaozhi.modules.device.dto.DeviceReportRespDTO;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.vo.UserShowDeviceListVO;

public interface DeviceService extends BaseService<DeviceEntity> {
    /**
     * Get the online data of a device
     */
    String getDeviceOnlineData(String agentId);

    /**
     * Check whether a device is activated
     */
    DeviceReportRespDTO checkDeviceActive(String macAddress, String clientId,
            DeviceReportReqDTO deviceReport);

    /**
     * Get the devices of an agent of the user
     */
    List<DeviceEntity> getUserDevices(Long userId, String agentId);

    /**
     * Get the devices of an agent of the user (with time zone handling)
     */
    List<UserShowDeviceListVO> getUserDeviceList(Long userId, String agentId);

    /**
     * Unbind a device
     */
    void unbindDevice(Long userId, String deviceId);

    /**
     * Activate a device
     */
    Boolean deviceActivation(String agentId, String activationCode);

    /**
     * Delete all devices of this user
     * 
     * @param userId User ID
     */
    void deleteByUserId(Long userId);

    /**
     * Delete all devices of the given agent
     * 
     * @param agentId Agent ID
     */
    void deleteByAgentId(String agentId);

    /**
     * Get the number of devices of the given user
     * 
     * @param userId User ID
     * @return Number of devices
     */
    Long selectCountByUserId(Long userId);

    /**
     * Get a page of all devices
     *
     * @param dto Parameters of the paged query
     * @return Page of the list
     */
    PageData<UserShowDeviceListVO> page(DevicePageUserDTO dto);

    /**
     * Get a device by MAC address
     * 
     * @param macAddress MAC address
     * @return Device information
     */
    DeviceEntity getDeviceByMacAddress(String macAddress);

    /**
     * Get a device of the logged-in user by MAC address
     * <p>
     * Returns null if the device does not exist or does not belong to the current user, so callers do not have to
     * compare the owner themselves.
     *
     * @param macAddress MAC address
     * @return The device of the current user, or null if it does not exist or the user has no permission
     */
    DeviceEntity getOwnedDeviceByMacAddress(String macAddress);

    /**
     * Get the activation code by device ID
     * 
     * @param deviceId Device ID
     * @return Activation code
     */
    String geCodeByDeviceId(String deviceId);

    /**
     * Get the most recent last connection time among the devices of the agent
     * 
     * @param agentId Agent ID
     * @return The most recent last connection time of the devices
     */
    Date getLatestLastConnectionTime(String agentId);

    /**
     * Add a device by hand
     */
    void manualAddDevice(Long userId, DeviceManualAddDTO dto);

    /**
     * Update the connection information of a device
     */
    void updateDeviceConnectionInfo(String agentId, String deviceId, String appVersion);

    /**
     * Generate a WebSocket authentication token
     *
     * @param clientId Client ID
     * @param username Username (usually the deviceId)
     * @return The authentication token
     * @throws Exception If the token cannot be generated
     */
    String generateWebSocketToken(String clientId, String username) throws Exception;

    /**
     * Check the token that a device got at startup, as the Python server does. Always true if authentication is off
     *
     * @param authorization Authorization header, with or without "Bearer"
     * @param clientId      Client ID
     * @param macAddress    MAC address
     */
    boolean isDeviceTokenValid(String authorization, String clientId, String macAddress);

    /**
     * Search for devices by MAC address
     *
     * @param macAddress MAC address keyword
     * @param userId     User ID
     * @return List of devices
     */
    List<DeviceEntity> searchDevicesByMacAddress(String macAddress, Long userId);

    /**
     * Get the tools of a device
     */
    Object getDeviceTools(String deviceId);

    /**
     * Call a device tool
     */
    Object callDeviceTool(String deviceId, String toolName, Map<String, Object> arguments);

    }