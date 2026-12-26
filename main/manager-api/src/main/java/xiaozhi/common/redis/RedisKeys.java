package xiaozhi.common.redis;

/**
 * Redis key constants
 * Website: https://www.renren.io
 */
public class RedisKeys {
    /**
     * Key of the system parameters
     */
    public static String getSysParamsKey() {
        return "sys:params";
    }

    /**
     * Key of a captcha
     */
    public static String getCaptchaKey(String uuid) {
        return "sys:captcha:" + uuid;
    }

    /**
     * Key of the verification code of an unregistered device
     */
    public static String getDeviceCaptchaKey(String captcha) {
        return "sys:device:captcha:" + captcha;
    }

    /**
     * Key of a user ID
     */
    public static String getUserIdKey(Long userid) {
        return "sys:username:id:" + userid;
    }

    /**
     * Key of a model name
     */
    public static String getModelNameById(String id) {
        return "model:name:" + id;
    }

    /**
     * Key of a model configuration
     */
    public static String getModelConfigById(String id) {
        return "model:data:" + id;
    }

    /**
     * Get the cache key of a voice name
     */
    public static String getTimbreNameById(String id) {
        return "timbre:name:" + id;
    }

    /**
     * Get the cache key of a device count
     */
    public static String getAgentDeviceCountById(String id) {
        return "agent:device:count:" + id;
    }

    /**
     * Get the cache key of the last connection time of an agent
     */
    public static String getAgentDeviceLastConnectedAtById(String id) {
        return "agent:device:lastConnected:" + id;
    }

    /**
     * Get the cache key of the system configuration
     */
    public static String getServerConfigKey() {
        return "server:config";
    }

    /**
     * Get the cache key of the voice details
     */
    public static String getTimbreDetailsKey(String id) {
        return "timbre:details:" + id;
    }

    /**
     * Get the key of the version number
     */
    public static String getVersionKey() {
        return "sys:version";
    }

    /**
     * Key of an OTA firmware ID
     */
    public static String getOtaIdKey(String uuid) {
        return "ota:id:" + uuid;
    }

    /**
     * Key of the download count of an OTA firmware
     */
    public static String getOtaDownloadCountKey(String uuid) {
        return "ota:download:count:" + uuid;
    }

    /**
     * Get the cache key of dictionary data
     */
    public static String getDictDataByTypeKey(String dictType) {
        return "sys:dict:data:" + dictType;
    }

    /**
     * Get the cache key of an agent audio ID
     */
    public static String getAgentAudioIdKey(String uuid) {
        return "agent:audio:id:" + uuid;
    }

    /**
     * Get the cache key of an SMS verification code
     */
    public static String getSMSValidateCodeKey(String phone) {
        return "sms:Validate:Code:" + phone;
    }

    /**
     * Get the cache key of the time an SMS verification code was last sent
     */
    public static String getSMSLastSendTimeKey(String phone) {
        return "sms:Validate:Code:" + phone + ":last_send_time";
    }

    /**
     * Get the cache key of the number of SMS verification codes sent today
     */
    public static String getSMSTodayCountKey(String phone) {
        return "sms:Validate:Code:" + phone + ":today_count";
    }

    /**
     * Key of a chat history UUID mapping
     */
    public static String getChatHistoryKey(String uuid) {
        return "agent:chat:history:" + uuid;
    }

    /**
     * Get the cache key of a voice clone audio ID
     */
    public static String getVoiceCloneAudioIdKey(String uuid) {
        return "voiceClone:audio:id:" + uuid;
    }

    /**
     * Get the cache key of a knowledge base
     */
    public static String getKnowledgeBaseCacheKey(String datasetId) {
        return "knowledge:base:" + datasetId;
    }

    /**
     * Get the key that marks a temporarily registered device
     */
    public static String getTmpRegisterMacKey(String deviceId) {
        return "tmp_register_mac:" + deviceId;
    }

    /**
     * OTA device binding
     */
    public static String getOtaActivationCode(String activationCode) {
        return "ota:activation:code:" + activationCode;
    }

    /**
     * MAC information of a device, from OTA
     */
    public static String getOtaDeviceActivationInfo(String deviceId) {
        return "ota:activation:data:" + deviceId;
    }

    /**
     * Number of OTA uploads
     */
    public static String getOtaUploadCountKey(Long username) {
        return "ota:upload:count:" + username;
    }

    /**
     * Cache key of the device address book
     */
    public static String getAddressBookKey() {
        return "device:address_book:all";
    }

}
