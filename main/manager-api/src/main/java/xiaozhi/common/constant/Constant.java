package xiaozhi.common.constant;

import lombok.Getter;

/**
 * Constants
 * Website: https://www.renren.io
 */
public interface Constant {
    /**
     * Success
     */
    int SUCCESS = 1;
    /**
     * Failure
     */
    int FAIL = 0;
    /**
     * OK
     */
    String OK = "OK";
    /**
     * User ID
     */
    String USER_KEY = "userId";
    /**
     * ID of the root menu node
     */
    Long MENU_ROOT = 0L;
    /**
     * ID of the root department node
     */
    Long DEPT_ROOT = 0L;
    /**
     * ID of the root dictionary node
     */
    Long DICT_ROOT = 0L;
    /**
     * Ascending
     */
    String ASC = "asc";
    /**
     * Descending
     */
    String DESC = "desc";
    /**
     * Name of the creation time field
     */
    String CREATE_DATE = "create_date";

    /**
     * Name of the creation time field
     */
    String ID = "id";

    /**
     * Data permission filter
     */
    String SQL_FILTER = "sqlFilter";

    /**
     * Current page number
     */
    String PAGE = "page";
    /**
     * Number of records per page
     */
    String LIMIT = "limit";
    /**
     * Sort field
     */
    String ORDER_FIELD = "orderField";
    /**
     * Sort order
     */
    String ORDER = "order";

    /**
     * Authorization request header
     */
    String AUTHORIZATION = "Authorization";

    /**
     * Server secret
     */
    String SERVER_SECRET = "server.secret";

    /**
     * SM2 public key
     */
    String SM2_PUBLIC_KEY = "server.public_key";

    /**
     * SM2 private key
     */
    String SM2_PRIVATE_KEY = "server.private_key";

    /**
     * WebSocket address
     */
    String SERVER_WEBSOCKET = "server.websocket";

    /**
     * MQTT gateway settings
     */
    String SERVER_MQTT_GATEWAY = "server.mqtt_gateway";

    /**
     * OTA address
     */
    String SERVER_OTA = "server.ota";

    /**
     * Whether users can register
     */
    String SERVER_ALLOW_USER_REGISTER = "server.allow_user_register";

    /**
     * Console address shown with the six-digit verification code
     */
    String SERVER_FRONTED_URL = "server.fronted_url";

    /**
     * Path separator
     */
    String FILE_EXTENSION_SEG = ".";

    /**
     * MCP access point path
     */
    String SERVER_MCP_ENDPOINT = "server.mcp_endpoint";

    /**
     * MCP access point path
     */
    String SERVER_VOICE_PRINT = "server.voice_print";

    /**
     * MQTT key
     */
    String SERVER_MQTT_SECRET = "server.mqtt_signature_key";

    /**
     * WebSocket authentication switch
     */
    String SERVER_AUTH_ENABLED = "server.auth.enabled";

    /**
     * System feature menu settings
     */
    String SYSTEM_WEB_MENU = "system-web.menu";

    /**
     * No memory
     */
    String MEMORY_NO_MEM = "Memory_nomem";

    /**
     * Report chat history only (no summary)
     */
    String MEMORY_MEM_REPORT_ONLY = "Memory_mem_report_only";

    /**
     * Mem0AI memory
     */
    String MEMORY_MEM0AI = "Memory_mem0ai";

    /**
     * PowerMem memory
     */
    String MEMORY_POWERMEM = "Memory_powermem";

    /**
     * Volcano Engine bidirectional streaming voice cloning
     */
    String VOICE_CLONE_HUOSHAN_DOUBLE_STREAM = "huoshan_double_stream";

    /**
     * RAG configuration type
     */
    String RAG_CONFIG_TYPE = "RAG";

    enum SysBaseParam {
        /**
         * ICP filing number
         */
        BEIAN_ICP_NUM("server.beian_icp_num"),
        /**
         * Public security filing number
         */
        BEIAN_GA_NUM("server.beian_ga_num"),
        /**
         * System name
         */
        SERVER_NAME("server.name");

        private String value;

        SysBaseParam(String value) {
            this.value = value;
        }

        public String getValue() {
            return value;
        }
    }

    /**
     * Training status
     */
    enum TrainStatus {
        /**
         * Not trained
         */
        NOT_TRAINED(0),
        /**
         * Training
         */
        TRAINING(1),
        /**
         * Trained
         */
        TRAINED(2),
        /**
         * Training failed
         */
        TRAIN_FAILED(3);

        private final int code;

        TrainStatus(int code) {
            this.code = code;
        }

        public int getCode() {
            return code;
        }
    }

    /**
     * System text messages
     */
    enum SysMSMParam {
        /**
         * Alibaba Cloud access key ID
         */
        ALIYUN_SMS_ACCESS_KEY_ID("aliyun.sms.access_key_id"),
        /**
         * Alibaba Cloud access key secret
         */
        ALIYUN_SMS_ACCESS_KEY_SECRET("aliyun.sms.access_key_secret"),
        /**
         * Alibaba Cloud SMS signature
         */
        ALIYUN_SMS_SIGN_NAME("aliyun.sms.sign_name"),
        /**
         * Alibaba Cloud SMS template
         */
        ALIYUN_SMS_SMS_CODE_TEMPLATE_CODE("aliyun.sms.sms_code_template_code"),
        /**
         * Maximum number of text messages per phone number
         */
        SERVER_SMS_MAX_SEND_COUNT("server.sms_max_send_count"),
        /**
         * Whether registration by phone is on
         */
        SERVER_ENABLE_MOBILE_REGISTER("server.enable_mobile_register");

        private String value;

        SysMSMParam(String value) {
            this.value = value;
        }

        public String getValue() {
            return value;
        }
    }

    /**
     * Data status
     */
    enum DataOperation {
        /**
         * Inserted
         */
        INSERT("I"),
        /**
         * Modified
         */
        UPDATE("U"),
        /**
         * Deleted
         */
        DELETE("D");

        private String value;

        DataOperation(String value) {
            this.value = value;
        }

        public String getValue() {
            return value;
        }
    }

    @Getter
    enum ChatHistoryConfEnum {
        IGNORE(0, "Do not record"),
        RECORD_TEXT(1, "Record text"),
        RECORD_TEXT_AUDIO(2, "Record text and audio");

        private final int code;
        private final String name;

        ChatHistoryConfEnum(int code, String name) {
            this.code = code;
            this.name = name;
        }
    }

    /**
     * Version number
     */
    public static final String VERSION = "0.9.9";

    /**
     * Version of the cached data. The cache is cleared at startup when it changes.
     * Raise the suffix when a migration changes cached data without a new VERSION.
     */
    public static final String CACHE_VERSION = VERSION + "-2";

    /**
     * Invalid firmware URL
     */
    String INVALID_FIRMWARE_URL = "http://xiaozhi.server.com:8002/xiaozhi/otaMag/download/NOT_ACTIVATED_FIRMWARE_THIS_IS_A_INVALID_URL";

    /**
     * Dictionary type
     */
    enum DictType {
        /**
         * Phone country code
         */
        MOBILE_AREA("MOBILE_AREA");

        private String value;

        DictType(String value) {
            this.value = value;
        }

        public String getValue() {
            return value;
        }
    }
}