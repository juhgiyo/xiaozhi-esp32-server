package xiaozhi.common.exception;

/**
 * Error codes of 5 digits: the first 2 are the module code and the last 3 are the business code
 * <p>
 * For example, in 10001, 10 is the system module and 001 is the business code
 * </p>
 * Copyright (c) Renren Open Source All rights reserved.
 * Website: https://www.renren.io
 */
public interface ErrorCode {
    int INTERNAL_SERVER_ERROR = 500;
    int UNAUTHORIZED = 401;
    int FORBIDDEN = 403;

    int NOT_NULL = 10001;
    int DB_RECORD_EXISTS = 10002;
    int PARAMS_GET_ERROR = 10003;
    int ACCOUNT_PASSWORD_ERROR = 10004;
    int ACCOUNT_DISABLE = 10005;
    int IDENTIFIER_NOT_NULL = 10006;
    int CAPTCHA_ERROR = 10007;
    int PHONE_NOT_NULL = 10008;
    int PASSWORD_ERROR = 10009;

    int SUPERIOR_DEPT_ERROR = 10011;
    int SUPERIOR_MENU_ERROR = 10012;
    int DATA_SCOPE_PARAMS_ERROR = 10013;
    int DEPT_SUB_DELETE_ERROR = 10014;
    int DEPT_USER_DELETE_ERROR = 10015;

    int UPLOAD_FILE_EMPTY = 10019;
    int TOKEN_NOT_EMPTY = 10020;
    int TOKEN_INVALID = 10021;
    int ACCOUNT_LOCK = 10022;

    int OSS_UPLOAD_FILE_ERROR = 10024;

    int REDIS_ERROR = 10027;
    int JOB_ERROR = 10028;
    int INVALID_SYMBOL = 10029;
    int PASSWORD_LENGTH_ERROR = 10030;
    int PASSWORD_WEAK_ERROR = 10031;
    int DEL_MYSELF_ERROR = 10032;
    int DEVICE_CAPTCHA_ERROR = 10033;

    // Parameter validation error codes
    int PARAM_VALUE_NULL = 10034;
    int PARAM_TYPE_NULL = 10035;
    int PARAM_TYPE_INVALID = 10036;
    int PARAM_NUMBER_INVALID = 10037;
    int PARAM_BOOLEAN_INVALID = 10038;
    int PARAM_ARRAY_INVALID = 10039;
    int PARAM_JSON_INVALID = 10040;

    int OTA_DEVICE_NOT_FOUND = 10041;
    int OTA_DEVICE_NEED_BIND = 10042;

    // Newer error codes
    int DELETE_DATA_FAILED = 10043;
    int USER_NOT_LOGIN = 10044;
    int WEB_SOCKET_CONNECT_FAILED = 10045;
    int VOICE_PRINT_SAVE_ERROR = 10046;
    int TODAY_SMS_LIMIT_REACHED = 10047;
    int OLD_PASSWORD_ERROR = 10048;
    int INVALID_LLM_TYPE = 10049;
    int TOKEN_GENERATE_ERROR = 10050;
    int RESOURCE_NOT_FOUND = 10051;

    // Newer error codes
    int DEFAULT_AGENT_NOT_FOUND = 10052;
    int AGENT_NOT_FOUND = 10053;
    int VOICEPRINT_API_NOT_CONFIGURED = 10054;
    int SMS_SEND_FAILED = 10055;
    int SMS_CONNECTION_FAILED = 10056;
    int AGENT_VOICEPRINT_CREATE_FAILED = 10057;
    int AGENT_VOICEPRINT_UPDATE_FAILED = 10058;
    int AGENT_VOICEPRINT_DELETE_FAILED = 10059;
    int SMS_SEND_TOO_FREQUENTLY = 10060;
    int ACTIVATION_CODE_EMPTY = 10061;
    int ACTIVATION_CODE_ERROR = 10062;
    int DEVICE_ALREADY_ACTIVATED = 10063;
    // Error when deleting the default model
    int DEFAULT_MODEL_DELETE_ERROR = 10064;
    // Login error codes
    int ADD_DATA_FAILED = 10065; // Failed to add the data
    int UPDATE_DATA_FAILED = 10066; // Failed to update the data
    int SMS_CAPTCHA_ERROR = 10067; // Wrong SMS verification code
    int MOBILE_REGISTER_DISABLED = 10068; // Registration by phone is not on
    int USERNAME_NOT_PHONE = 10069; // The username is not a phone number
    int PHONE_ALREADY_REGISTERED = 10070; // The phone number is already registered
    int PHONE_NOT_REGISTERED = 10071; // The phone number is not registered
    int USER_REGISTER_DISABLED = 10072; // Users are not allowed to register
    int RETRIEVE_PASSWORD_DISABLED = 10073; // Password recovery is not on
    int PHONE_FORMAT_ERROR = 10074; // Wrong phone number format
    int SMS_CODE_ERROR = 10075; // Wrong phone verification code

    // Dictionary type error codes
    int DICT_TYPE_NOT_EXIST = 10076; // The dictionary type does not exist
    int DICT_TYPE_DUPLICATE = 10077; // Duplicate dictionary type code

    // Resource error codes
    int RESOURCE_READ_ERROR = 10078; // Failed to read the resource

    // Agent error codes
    int LLM_INTENT_PARAMS_MISMATCH = 10079; // The selected LLM and intent recognition do not match

    // Voiceprint error codes
    int VOICEPRINT_ALREADY_REGISTERED = 10080; // This voiceprint is already registered
    int VOICEPRINT_DELETE_ERROR = 10081; // Error when deleting the voiceprint
    int VOICEPRINT_UPDATE_NOT_ALLOWED = 10082; // The voiceprint cannot be changed, because the voice is already registered
    int VOICEPRINT_UPDATE_ADMIN_ERROR = 10083; // Error when updating the voiceprint. Contact the administrator
    int VOICEPRINT_API_URI_ERROR = 10084; // Wrong voiceprint API address
    int VOICEPRINT_AUDIO_NOT_BELONG_AGENT = 10085; // The audio data does not belong to the agent
    int VOICEPRINT_AUDIO_EMPTY = 10086; // The audio data is empty
    int VOICEPRINT_REGISTER_REQUEST_ERROR = 10087; // The request to save the voiceprint failed
    int VOICEPRINT_REGISTER_PROCESS_ERROR = 10088; // Failed to process saving the voiceprint
    int VOICEPRINT_UNREGISTER_REQUEST_ERROR = 10089; // The request to remove the voiceprint failed
    int VOICEPRINT_UNREGISTER_PROCESS_ERROR = 10090; // Failed to process removing the voiceprint
    int VOICEPRINT_IDENTIFY_REQUEST_ERROR = 10091; // The voiceprint recognition request failed

    int LLM_NOT_EXIST = 10092; // The selected LLM does not exist
    int MODEL_REFERENCED_BY_AGENT = 10093; // The model configuration is used by an agent and cannot be deleted
    int LLM_REFERENCED_BY_INTENT = 10094; // The LLM is used by an intent recognition configuration and cannot be deleted

    // Server management error codes
    int INVALID_SERVER_ACTION = 10095; // Invalid server operation
    int SERVER_WEBSOCKET_NOT_CONFIGURED = 10096; // The server WebSocket address is not configured
    int TARGET_WEBSOCKET_NOT_EXIST = 10097; // The target WebSocket address does not exist

    // Parameter validation error codes
    int WEBSOCKET_URLS_EMPTY = 10098; // The WebSocket address list cannot be empty
    int WEBSOCKET_URL_LOCALHOST = 10099; // The WebSocket address cannot use localhost or 127.0.0.1
    int WEBSOCKET_URL_FORMAT_ERROR = 10100; // Wrong WebSocket address format
    int WEBSOCKET_CONNECTION_FAILED = 10101; // The WebSocket connection test failed
    int OTA_URL_EMPTY = 10102; // The OTA address cannot be empty
    int OTA_URL_LOCALHOST = 10103; // The OTA address cannot use localhost or 127.0.0.1
    int OTA_URL_PROTOCOL_ERROR = 10104; // The OTA address must start with http or https
    int OTA_URL_FORMAT_ERROR = 10105; // The OTA address must end with /ota/
    int OTA_INTERFACE_ACCESS_FAILED = 10106; // Failed to access the OTA endpoint
    int OTA_INTERFACE_FORMAT_ERROR = 10107; // Wrong format of the OTA endpoint response
    int OTA_INTERFACE_VALIDATION_FAILED = 10108; // Failed to verify the OTA endpoint
    int MCP_URL_EMPTY = 10109; // The MCP address cannot be empty
    int MCP_URL_LOCALHOST = 10110; // The MCP address cannot use localhost or 127.0.0.1
    int MCP_URL_INVALID = 10111; // Not a valid MCP address
    int MCP_INTERFACE_ACCESS_FAILED = 10112; // Failed to access the MCP endpoint
    int MCP_INTERFACE_FORMAT_ERROR = 10113; // Wrong format of the MCP endpoint response
    int MCP_INTERFACE_VALIDATION_FAILED = 10114; // Failed to verify the MCP endpoint
    int VOICEPRINT_URL_EMPTY = 10115; // The voiceprint API address cannot be empty
    int VOICEPRINT_URL_LOCALHOST = 10116; // The voiceprint API address cannot use localhost or 127.0.0.1
    int VOICEPRINT_URL_INVALID = 10117; // Not a valid voiceprint API address
    int VOICEPRINT_URL_PROTOCOL_ERROR = 10118; // The voiceprint API address must start with http or https
    int VOICEPRINT_INTERFACE_ACCESS_FAILED = 10119; // Failed to access the voiceprint API
    int VOICEPRINT_INTERFACE_FORMAT_ERROR = 10120; // Wrong format of the voiceprint API response
    int VOICEPRINT_INTERFACE_VALIDATION_FAILED = 10121; // Failed to verify the voiceprint API
    int MQTT_SECRET_EMPTY = 10122; // The MQTT key cannot be empty
    int MQTT_SECRET_LENGTH_INSECURE = 10123; // The MQTT key is too short to be safe
    int MQTT_SECRET_CHARACTER_INSECURE = 10124; // The MQTT key must contain both uppercase and lowercase letters
    int MQTT_SECRET_WEAK_PASSWORD = 10125; // The MQTT key contains a weak password
    int DICT_LABEL_DUPLICATE = 10128; // Duplicate dictionary label
    int SM2_KEY_NOT_CONFIGURED = 10129; // The SM2 key is not configured
    int SM2_DECRYPT_ERROR = 10130; // SM2 decryption failed
    int MODEL_TYPE_PROVIDE_CODE_NOT_NULL = 10131; // modelType and provideCode cannot be empty

    // Chat history error codes
    int CHAT_HISTORY_NO_PERMISSION = 10132; // No permission to view the chat history of this agent
    int CHAT_HISTORY_SESSION_ID_NOT_NULL = 10133; // The session ID cannot be empty
    int CHAT_HISTORY_AGENT_ID_NOT_NULL = 10134; // The agent ID cannot be empty
    int CHAT_HISTORY_DOWNLOAD_FAILED = 10135; // Failed to download the chat history
    int DOWNLOAD_LINK_EXPIRED = 10136; // The download link has expired or is invalid
    int DOWNLOAD_LINK_INVALID = 10137; // The download link is invalid
    int CHAT_ROLE_USER = 10138; // User role
    int CHAT_ROLE_AGENT = 10139; // Agent role

    // Voice cloning error codes
    int VOICE_CLONE_AUDIO_EMPTY = 10140; // The audio file cannot be empty
    int VOICE_CLONE_NOT_AUDIO_FILE = 10141; // Only audio files are supported
    int VOICE_CLONE_AUDIO_TOO_LARGE = 10142; // The audio file cannot be larger than 10 MB
    int VOICE_CLONE_UPLOAD_FAILED = 10143; // Upload failed
    int VOICE_CLONE_RECORD_NOT_EXIST = 10144; // The voice clone record does not exist
    int VOICE_RESOURCE_INFO_EMPTY = 10145; // The voice resource information cannot be empty
    int VOICE_RESOURCE_PLATFORM_NAME_EMPTY = 10146; // The platform name cannot be empty
    int VOICE_RESOURCE_ID_EMPTY = 10147; // The voice ID cannot be empty
    int VOICE_RESOURCE_ACCOUNT_EMPTY = 10148; // The owner account cannot be empty
    int VOICE_RESOURCE_DELETE_ID_EMPTY = 10149; // The IDs of the voice resources to delete cannot be empty
    int VOICE_RESOURCE_NO_PERMISSION = 10150; // You do not have permission to change this record
    int VOICE_CLONE_AUDIO_NOT_UPLOADED = 10151; // Upload an audio file first
    int VOICE_CLONE_MODEL_CONFIG_NOT_FOUND = 10152; // Model configuration not found
    int VOICE_CLONE_MODEL_TYPE_NOT_FOUND = 10153; // Model type not found
    int VOICE_CLONE_TRAINING_FAILED = 10154; // Training failed
    int VOICE_CLONE_HUOSHAN_CONFIG_MISSING = 10155; // The Volcano Engine configuration is incomplete
    int VOICE_CLONE_RESPONSE_FORMAT_ERROR = 10156; // Wrong response format
    int VOICE_CLONE_REQUEST_FAILED = 10157; // The request failed
    int VOICE_CLONE_PREFIX = 10158; // Prefix of cloned voices
    int VOICE_ID_ALREADY_EXISTS = 10159; // The voice ID already exists
    int VOICE_CLONE_HUOSHAN_VOICE_ID_ERROR = 10160; // Wrong Volcano Engine voice ID format

    // Device error codes
    int MAC_ADDRESS_ALREADY_EXISTS = 10161; // The MAC address already exists
    // Model error codes
    int MODEL_PROVIDER_NOT_EXIST = 10162; // The provider does not exist

    // Knowledge base error codes
    int Knowledge_Base_RECORD_NOT_EXISTS = 10163; // The knowledge base record does not exist
    int RAG_CONFIG_NOT_FOUND = 10164; // RAG configuration not found
    int RAG_CONFIG_TYPE_ERROR = 10165; // Wrong RAG configuration type
    int RAG_DEFAULT_CONFIG_NOT_FOUND = 10166; // Default RAG configuration not found
    int RAG_API_ERROR = 10167; // The RAG call failed
    int UPLOAD_FILE_ERROR = 10168; // Failed to upload the file
    int NO_PERMISSION = 10169; // No permission
    int KNOWLEDGE_BASE_NAME_EXISTS = 10170; // A knowledge base with this name already exists
    int RAG_API_ERROR_URL_NULL = 10171; // base_url is empty in the RAG configuration. Complete the configuration
    int RAG_API_ERROR_API_KEY_NULL = 10172; // api_key is empty in the RAG configuration. Complete the configuration
    int RAG_API_ERROR_API_KEY_INVALID = 10173; // api_key in the RAG configuration is a placeholder. Replace it with the real API key
    int RAG_API_ERROR_URL_INVALID = 10174; // Wrong base_url format in the RAG configuration. Check the protocol
    int RAG_DATASET_ID_NOT_NULL = 10176; // dataset_id cannot be empty in the RAG configuration
    int RAG_MODEL_ID_NOT_NULL = 10177; // model_id cannot be empty in the RAG configuration
    int RAG_DATASET_ID_AND_MODEL_ID_NOT_NULL = 10178; // dataset_id and model_id cannot be empty in the RAG configuration
    int RAG_FILE_NAME_NOT_NULL = 10179; // The file name cannot be empty
    int RAG_FILE_CONTENT_EMPTY = 10180; // The file content cannot be empty

    // Device error codes (more)
    int MCA_NOT_NULL = 10175; // The MAC address cannot be empty

    // Voice cloning (more)
    int VOICE_CLONE_NAME_NOT_NULL = 10181; // The voice clone name cannot be empty
    int VOICE_CLONE_AUDIO_NOT_FOUND = 10182; // The voice clone audio does not exist

    // Agent template error codes (more)
    int AGENT_TEMPLATE_NOT_FOUND = 10183; // Default agent not found

    // Knowledge base adapter error codes
    int RAG_ADAPTER_TYPE_NOT_SUPPORTED = 10184; // Unsupported adapter type
    int RAG_CONFIG_VALIDATION_FAILED = 10185; // Failed to validate the RAG configuration
    int RAG_ADAPTER_CREATION_FAILED = 10186; // Failed to create the adapter
    int RAG_ADAPTER_INIT_FAILED = 10187; // Failed to initialize the adapter
    int RAG_ADAPTER_CONNECTION_FAILED = 10188; // The adapter connection test failed
    int RAG_ADAPTER_OPERATION_FAILED = 10189; // The adapter operation failed
    int RAG_ADAPTER_NOT_FOUND = 10190; // Adapter not found
    int RAG_ADAPTER_CACHE_ERROR = 10191; // Adapter cache error
    int RAG_ADAPTER_TYPE_NOT_FOUND = 10192; // Adapter type not found

    // Device tool error codes
    int DEVICE_ID_NOT_NULL = 10193; // The device ID cannot be empty
    int DEVICE_NOT_EXIST = 10194; // The device does not exist
    int OTA_UPLOAD_COUNT_EXCEED = 10195; // Too many OTA uploads

    // Agent tag error codes
    int AGENT_TAG_NAME_DUPLICATE = 10196; // The tag name already exists
    int AGENT_TAG_NAME_EMPTY = 10197; // The tag name cannot be empty
    int AGENT_TAG_NOT_EXIST = 10198; // The tag does not exist

    int RAG_DOCUMENT_PARSING_DELETE_ERROR = 10199; // The document is being parsed and cannot be deleted

    // Agent MCP error codes
    int MCP_ACCESS_POINT_ADDRESS_NO_PERMISSION = 10200; // No permission to view the MCP access point address of this agent
    int MCP_ACCESS_POINT_ADDRESS_NOT_CONFIGURED = 10201; // Ask the administrator to configure the MCP access point address in Params Management
    int MCP_ACCESS_POINT_TOOLS_LIST_NO_PERMISSION = 10202; // No permission to view the MCP tool list of this agent

    // Replacement word error codes
    int CORRECT_WORD_FILE_NAME_EXISTS = 10203; // The file name already exists
    int FILE_SIZE_OVER_LIMIT = 10204; // The file is too large
    int PARAM_VALIDATE_FAILED = 10205; // Parameter validation failed (too many items, or the owner of a document cannot be confirmed)

    // Reminder error codes
    int REMINDER_NOT_EXIST = 10206; // The reminder does not exist
    int REMINDER_NO_DATE = 10207; // The time has passed, or the settings never lead to a date
    int REMINDER_TOO_MANY = 10208; // The user has too many reminders
}
