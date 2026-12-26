package xiaozhi.modules.agent.service.impl;

import java.net.URI;
import java.net.URISyntaxException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;

import org.apache.commons.lang3.StringUtils;
import org.springframework.stereotype.Service;

import cn.hutool.crypto.digest.DigestUtil;
import lombok.AllArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import xiaozhi.common.constant.Constant;
import xiaozhi.common.utils.AESUtils;
import xiaozhi.common.utils.JsonUtils;
import xiaozhi.modules.agent.Enums.XiaoZhiMcpJsonRpcJson;
import xiaozhi.modules.agent.service.AgentMcpAccessPointService;
import xiaozhi.modules.sys.service.SysParamsService;
import xiaozhi.modules.sys.utils.WebSocketClientManager;

@AllArgsConstructor
@Service
@Slf4j
public class AgentMcpAccessPointServiceImpl implements AgentMcpAccessPointService {
    // Maximum number of tools/list pages. Prevents an endless loop if the access point keeps returning a
    // nextCursor
    private static final int MAX_TOOLS_LIST_PAGES = 50;

    private SysParamsService sysParamsService;

    @Override
    public String getAgentMcpAccessAddress(String id) {
        // Get the MCP address
        String url = sysParamsService.getValue(Constant.SERVER_MCP_ENDPOINT, true);
        if (StringUtils.isBlank(url) || "null".equals(url)) {
            return null;
        }
        URI uri = getURI(url);
        // Get the URL prefix of the agent MCP
        String agentMcpUrl = getAgentMcpUrl(uri);
        // Get the key
        String key = getSecretKey(uri);
        // Get the encrypted token
        String encryptToken = encryptToken(id, key);
        // URL-encode the token
        String encodedToken = URLEncoder.encode(encryptToken, StandardCharsets.UTF_8);
        // Return the path of the agent MCP
        agentMcpUrl = "%s/mcp/?token=%s".formatted(agentMcpUrl, encodedToken);
        return agentMcpUrl;
    }

    @Override
    public List<String> getAgentMcpToolsList(String id) {
        String wsUrl = getAgentMcpAccessAddress(id);
        if (StringUtils.isBlank(wsUrl)) {
            return List.of();
        }

        // Replace /mcp with /call
        wsUrl = wsUrl.replace("/mcp/", "/call/");

        try {
            // Create the WebSocket connection with a longer timeout of 15 seconds
            try (WebSocketClientManager client = WebSocketClientManager.build(
                    new WebSocketClientManager.Builder()
                            .uri(wsUrl)
                            .bufferSize(1024 * 1024)
                            .connectTimeout(8, TimeUnit.SECONDS)
                            .maxSessionDuration(10, TimeUnit.SECONDS))) {

                // Step 1: send the initialize message and wait for the response
                log.info("Sending the MCP initialize message, agent ID: {}", id);
                client.sendText(XiaoZhiMcpJsonRpcJson.getInitializeJson());

                // Wait for the initialize response (id=1). This is driven by the response, not by a fixed delay
                List<String> initResponses = client.listenerWithoutClose(response -> {
                    try {
                        Map<String, Object> jsonMap = JsonUtils.parseMap(response);
                        if (jsonMap != null && Integer.valueOf(1).equals(jsonMap.get("id"))) {
                            // Check for the result field, which means that initialization succeeded
                            return jsonMap.containsKey("result") && !jsonMap.containsKey("error");
                        }
                        return false;
                    } catch (Exception e) {
                        log.warn("Failed to parse the initialize response: {}", response, e);
                        return false;
                    }
                });

                // Check the initialize response
                boolean initSucceeded = false;
                for (String response : initResponses) {
                    try {
                        Map<String, Object> jsonMap = JsonUtils.parseMap(response);
                        if (jsonMap != null && Integer.valueOf(1).equals(jsonMap.get("id"))) {
                            if (jsonMap.containsKey("result")) {
                                log.info("MCP initialized, agent ID: {}", id);
                                initSucceeded = true;
                                break;
                            } else if (jsonMap.containsKey("error")) {
                                log.error("MCP initialization failed, agent ID: {}, error: {}", id, jsonMap.get("error"));
                                return List.of();
                            }
                        }
                    } catch (Exception e) {
                        log.warn("Failed to handle the initialize response: {}", response, e);
                    }
                }

                if (!initSucceeded) {
                    log.error("Did not receive a valid MCP initialize response, agent ID: {}", id);
                    return List.of();
                }

                // Step 2: send the initialized notification, only after the initialize response has arrived
                log.info("Sending the MCP initialized notification, agent ID: {}", id);
                client.sendText(XiaoZhiMcpJsonRpcJson.getNotificationsInitializedJson());

                // Step 3: get the tool list page by page, following nextCursor until all pages are read
                List<String> allTools = new ArrayList<>();
                String cursor = null;
                for (int page = 0; page < MAX_TOOLS_LIST_PAGES; page++) {
                    log.info("Sending the MCP tool list request, agent ID: {}, page {}, cursor: {}", id, page + 1, cursor);
                    client.sendText(XiaoZhiMcpJsonRpcJson.getToolsListJson(cursor));

                    // Wait for the tool list response of this page (id=2). Keep the connection open to read more
                    // pages
                    List<String> toolsResponses = client.listenerWithoutClose(response -> {
                        try {
                            Map<String, Object> jsonMap = JsonUtils.parseMap(response);
                            return jsonMap != null && Integer.valueOf(2).equals(jsonMap.get("id"));
                        } catch (Exception e) {
                            log.warn("Failed to parse the tool list response: {}", response, e);
                            return false;
                        }
                    });

                    String nextCursor = null;
                    for (String response : toolsResponses) {
                        try {
                            Map<String, Object> jsonMap = JsonUtils.parseMap(response);
                            if (jsonMap != null && Integer.valueOf(2).equals(jsonMap.get("id"))) {
                                // Check for the result field
                                Object resultObj = jsonMap.get("result");
                                if (resultObj instanceof Map<?, ?>) {
                                    Map<String, Object> resultMap = JsonUtils.toStringObjectMap(resultObj);
                                    Object toolsObj = resultMap.get("tools");
                                    if (toolsObj instanceof List<?>) {
                                        List<Map<String, Object>> toolsList = JsonUtils.toStringObjectMapList(toolsObj);
                                        for (Map<String, Object> tool : toolsList) {
                                            String name = String.class.cast(tool.get("name"));
                                            if (name != null && !allTools.contains(name)) {
                                                allTools.add(name);
                                            }
                                        }
                                    }
                                    Object nextCursorObj = resultMap.get("nextCursor");
                                    if (nextCursorObj instanceof String value && !value.isEmpty()) {
                                        nextCursor = value;
                                    }
                                } else if (jsonMap.containsKey("error")) {
                                    log.error("Failed to get the tool list, agent ID: {}, error: {}", id, jsonMap.get("error"));
                                    return List.of();
                                }
                            }
                        } catch (Exception e) {
                            log.warn("Failed to handle the tool list response: {}", response, e);
                        }
                    }

                    if (nextCursor == null) {
                        break;
                    }
                    cursor = nextCursor;
                }

                log.info("Got the MCP tool list, agent ID: {}, number of tools: {}", id, allTools.size());
                return allTools.stream().sorted().collect(Collectors.toList());

            }
        } catch (Exception e) {
            log.error("Failed to get the MCP tool list of the agent, agent ID: {}, reason: {}", id, e.getMessage());
            return List.of();
        }
    }

    /**
     * Get the URI object
     * 
     * @param url Path
     * @return URI object
     */
    private static URI getURI(String url) {
        try {
            return new URI(url);
        } catch (URISyntaxException e) {
            log.error("Wrong path format, path: {},\nerror: {}", url, e.getMessage());
            throw new RuntimeException("The MCP address is wrong. Correct the MCP access point address in Params Management");
        }
    }

    /**
     * Get the key
     *
     * @param uri MCP address
     * @return Key
     */
    private static String getSecretKey(URI uri) {
        // Get the parameters
        String query = uri.getQuery();
        // Get the AES key
        String str = "key=";
        return query.substring(query.indexOf(str) + str.length());
    }

    /**
     * Get the MCP access point URL of the agent
     *
     * @param uri MCP address
     * @return MCP access point URL of the agent
     */
    private String getAgentMcpUrl(URI uri) {
        // Get the protocol
        String wsScheme = (uri.getScheme().equals("https")) ? "wss" : "ws";
        // Get the host, port, and path
        String path = uri.getSchemeSpecificPart();
        // Get the path up to the last /
        path = path.substring(0, path.lastIndexOf("/"));
        return wsScheme + ":" + path;
    }

    /**
     * Get the token with the encrypted agent ID
     *
     * @param agentId Agent ID
     * @param key     Encryption key
     * @return Encrypted token
     */
    private static String encryptToken(String agentId, String key) {
        // Hash the agent ID with MD5
        String md5 = DigestUtil.md5Hex(agentId);
        // Text to encrypt with AES
        String json = "{\"agentId\": \"%s\"}".formatted(md5);
        // The encrypted token
        return AESUtils.encrypt(key, json);
    }
}
