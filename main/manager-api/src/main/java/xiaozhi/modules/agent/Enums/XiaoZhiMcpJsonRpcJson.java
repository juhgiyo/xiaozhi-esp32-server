package xiaozhi.modules.agent.Enums;

import xiaozhi.common.utils.JsonUtils;
import xiaozhi.common.utils.JsonRpcTwo;

import java.util.Map;


/**
 * Xiaozhi MCP JSON-RPC requests
 */
public class XiaoZhiMcpJsonRpcJson {
    // Xiaozhi MCP initialize request
    private static final String INITIALIZE_JSON;
    // Xiaozhi MCP notification sent after initialization succeeds
    private static final String NOTIFICATIONS_INITIALIZED_JSON;
    // Xiaozhi MCP request for the tool list
    private static final String TOOLS_LIST_REQUEST;
    // Lazy loading
    static {
        INITIALIZE_JSON = JsonUtils.toJsonString(new JsonRpcTwo("initialize",
                Map.of(
                        "protocolVersion", "2024-11-05",
                        "capabilities", Map.of(
                                "roots", Map.of("listChanged", false),
                                "sampling", Map.of()),
                        "clientInfo", Map.of(
                                "name", "xz-mcp-broker",
                                "version", "0.0.1")),
                1));
        NOTIFICATIONS_INITIALIZED_JSON = "{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}";
        TOOLS_LIST_REQUEST = JsonUtils.toJsonString(new JsonRpcTwo("tools/list", null, 2));
    }
    public static String getInitializeJson(){
        return INITIALIZE_JSON;
    }
    public static String getNotificationsInitializedJson(){
        return NOTIFICATIONS_INITIALIZED_JSON;
    }
    public static String getToolsListJson(){
        return TOOLS_LIST_REQUEST;
    }

    /**
     * tools/list request with a page cursor. With an empty cursor, it is the same as the version without
     * parameters
     */
    public static String getToolsListJson(String cursor){
        if (cursor == null || cursor.isEmpty()) {
            return TOOLS_LIST_REQUEST;
        }
        return JsonUtils.toJsonString(new JsonRpcTwo("tools/list",
                Map.of("cursor", cursor), 2));
    }

}
