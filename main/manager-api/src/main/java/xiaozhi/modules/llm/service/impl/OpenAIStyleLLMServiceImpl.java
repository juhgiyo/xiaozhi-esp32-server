package xiaozhi.modules.llm.service.impl;

import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

import org.apache.commons.lang3.StringUtils;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import cn.hutool.json.JSONArray;
import cn.hutool.json.JSONObject;
import cn.hutool.json.JSONUtil;
import lombok.extern.slf4j.Slf4j;
import xiaozhi.common.utils.PlaceholderUtils;
import xiaozhi.modules.llm.service.LLMService;
import xiaozhi.modules.model.entity.ModelConfigEntity;
import xiaozhi.modules.model.service.ModelConfigService;

/**
 * LLM service for APIs in the OpenAI style
 * Supports models with an API compatible with OpenAI, such as Alibaba Cloud, DeepSeek, and ChatGLM
 */
@Slf4j
@Service
public class OpenAIStyleLLMServiceImpl implements LLMService {

    // Platform domains where thinking mode must be turned off, with the parameters for it
    private static final Map<String, Map<String, Object>> THINKING_DISABLED_DOMAINS = new LinkedHashMap<>();
    static {
        THINKING_DISABLED_DOMAINS.put("aliyuncs.com", Map.of("enable_thinking", false));
        Map<String, Object> thinkingDisabled = Map.of("thinking", Map.of("type", "disabled"));
        THINKING_DISABLED_DOMAINS.put("deepseek.com", thinkingDisabled);
        THINKING_DISABLED_DOMAINS.put("bigmodel.cn", thinkingDisabled);
        THINKING_DISABLED_DOMAINS.put("moonshot.cn", thinkingDisabled);
        THINKING_DISABLED_DOMAINS.put("volces.com", thinkingDisabled);
    }

    // Regional addresses look like eu.api.openai.com
    private static final Pattern OPENAI_URL = Pattern.compile("^https?://([^/@]+\\.)?api\\.openai\\.com([:/]|$)",
            Pattern.CASE_INSENSITIVE);

    // The OpenAI-compatible address of Google Gemini
    private static final String GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai";

    @Autowired
    private ModelConfigService modelConfigService;

    private final RestTemplate restTemplate = new RestTemplate();

    /**
     * Without a real API key, no request may be sent: it would fail, but the service would still get the conversation
     */
    private static boolean hasApiKey(String apiKey) {
        return StringUtils.isNotBlank(apiKey) && !PlaceholderUtils.isPlaceholder(apiKey);
    }

    /**
     * Turn off thinking mode depending on the domain
     */
    private void applyThinkingDisabled(String baseUrl, Map<String, Object> requestBody) {
        for (Map.Entry<String, Map<String, Object>> entry : THINKING_DISABLED_DOMAINS.entrySet()) {
            if (baseUrl.contains(entry.getKey())) {
                requestBody.putAll(entry.getValue());
                log.info("Turned off thinking mode for the domain {}, parameters: {}", baseUrl, entry.getValue());
                break;
            }
        }
    }

    /**
     * OpenAI's own models reject max_tokens, and some reject temperature. Compatible services still use both.
     * OpenAI is also asked not to store the conversation
     */
    private static void applyOpenAiParameters(String baseUrl, Map<String, Object> requestBody) {
        if (baseUrl.trim().startsWith(GEMINI_BASE_URL)) {
            // Thinking counts here as well, and cannot be turned off
            requestBody.compute("max_tokens", (key, value) -> Math.max((Integer) value, 1000));
            return;
        }
        if (!OPENAI_URL.matcher(baseUrl.trim()).find()) {
            return;
        }
        // Thinking counts too, so a small limit could leave nothing for the answer
        int maxTokens = (Integer) requestBody.remove("max_tokens");
        requestBody.put("max_completion_tokens", Math.max(maxTokens, 1000));
        requestBody.remove("temperature");
        requestBody.put("store", false);
    }

    private static final String DEFAULT_SUMMARY_PROMPT = """
            You are experienced at summarizing conversations into memory. Follow these rules:
            1. Summarize the important information about the user, so future conversations can be more personal
            2. Do not repeat yourself, and do not forget earlier memory. Do not drop or shorten the user's past memory unless it is longer than 1000 words
            3. Leave out anything that is not about the user, such as changing the device volume, playing music, the weather, exiting, or not wanting to talk
            4. Leave out today's date, time, and weather when they have nothing to do with events in the user's life. Stored as memory, they would mislead later conversations
            5. Leave out whether device commands succeeded or failed, and leave out small talk
            6. Do not summarize for the sake of it. If the chat has no meaningful content, you may return the past memory unchanged
            7. Return only the summary, and keep it within 1000 words
            8. Do not include code, XML, explanations, or notes. Take information only from the conversation, and never from examples
            9. If past memory is provided, merge the new conversation into it. Keep what is still valuable and add what is new and important
            10. Write the summary in the language the user speaks

            Past memory:
            {history_memory}

            New conversation:
            {conversation}""";

    private static final String DEFAULT_TITLE_PROMPT = """
            Write a short title (at most 6 words) for the conversation below, in the language the user speaks. Return only the title, without explanations or punctuation:
            {conversation}""";

    /**
     * The OpenAI-compatible endpoint of Ollama is under {base_url}/v1. This follows the ollama provider in
     * xiaozhi-server:
     * remove the trailing slash, then remove a full endpoint suffix entered by mistake, and add /v1 only if the
     * address is a bare host without a path.
     * An empty string returns null, which the caller rejects as an incomplete configuration
     */
    private static String normalizeOllamaBaseUrl(String baseUrl) {
        if (baseUrl == null) {
            return null;
        }
        String url = baseUrl.trim();
        if (url.isEmpty()) {
            return null;
        }
        while (url.endsWith("/")) {
            url = url.substring(0, url.length() - 1);
        }
        if (url.endsWith("/chat/completions")) {
            url = url.substring(0, url.length() - "/chat/completions".length());
            while (url.endsWith("/")) {
                url = url.substring(0, url.length() - 1);
            }
        }
        if (url.isEmpty()) {
            return null;
        }
        if (url.replaceFirst("^https?://[^/]+", "").isEmpty()) {
            url = url + "/v1";
        }
        return url;
    }

    /**
     * Get the OpenAI-compatible address of a model. The Gemini settings have no address
     */
    private static String getBaseUrl(JSONObject configJson) {
        String baseUrl = configJson.getStr("base_url");
        String type = configJson.getStr("type");
        if ("gemini".equalsIgnoreCase(type)) {
            return GEMINI_BASE_URL;
        }
        return "ollama".equalsIgnoreCase(type) ? normalizeOllamaBaseUrl(baseUrl) : baseUrl;
    }

    @Override
    public String generateSummary(String conversation) {
        return generateSummary(conversation, null, null);
    }

    @Override
    public String generateSummaryWithModel(String conversation, String modelId) {
        return generateSummary(conversation, null, modelId);
    }

    @Override
    public String generateSummary(String conversation, String promptTemplate, String modelId) {
        if (!isAvailable(modelId)) {
            log.warn("The LLM service is not available, so no summary can be generated");
            return SUMMARY_SERVICE_UNAVAILABLE;
        }

        try {
            // Get the LLM configuration from the console
            ModelConfigEntity llmConfig;
            if (modelId != null && !modelId.trim().isEmpty()) {
                // Get the configuration by model ID
                llmConfig = modelConfigService.getModelByIdFromCache(modelId);
            } else {
                // Use the default configuration, for compatibility
                llmConfig = getDefaultLLMConfig();
            }

            if (llmConfig == null || llmConfig.getConfigJson() == null) {
                log.error("No usable LLM configuration found, modelId: {}", modelId);
                return SUMMARY_MODEL_NOT_FOUND;
            }

            JSONObject configJson = llmConfig.getConfigJson();
            String baseUrl = getBaseUrl(configJson);
            String model = configJson.getStr("model_name");
            String apiKey = configJson.getStr("api_key");
            if ("ollama".equalsIgnoreCase(configJson.getStr("type"))) {
                // Ollama needs no authentication: if api_key is empty, use "ollama", the same as ollama.py in
                // xiaozhi-server
                if (StringUtils.isBlank(apiKey)) {
                    apiKey = "ollama";
                }
            }
            Double temperature = configJson.getDouble("temperature");
            Integer maxTokens = configJson.getInt("max_tokens");

            if (StringUtils.isBlank(baseUrl) || !hasApiKey(apiKey)) {
                log.error("The LLM configuration is incomplete, baseUrl or apiKey is not set");
                return SUMMARY_CONFIG_INCOMPLETE;
            }

            // Build the prompt
            String prompt = (promptTemplate != null ? promptTemplate : DEFAULT_SUMMARY_PROMPT).replace("{conversation}",
                    conversation);

            // Build the request body
            Map<String, Object> requestBody = new HashMap<>();
            requestBody.put("model", model != null ? model : "gpt-3.5-turbo");

            Map<String, Object> message = new HashMap<>();
            message.put("role", "user");
            message.put("content", prompt);

            requestBody.put("messages", List.of(message));
            requestBody.put("temperature", temperature != null ? temperature : 0.7);
            requestBody.put("max_tokens", maxTokens != null ? maxTokens : 2000);

            // Turn off thinking mode
            applyThinkingDisabled(baseUrl, requestBody);
            applyOpenAiParameters(baseUrl, requestBody);

            // Send the HTTP request
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            headers.set("Authorization", "Bearer " + apiKey);

            HttpEntity<Map<String, Object>> entity = new HttpEntity<>(requestBody, headers);

            // Build the full API URL
            String apiUrl = baseUrl;
            if (!apiUrl.endsWith("/chat/completions")) {
                if (!apiUrl.endsWith("/")) {
                    apiUrl += "/";
                }
                apiUrl += "chat/completions";
            }

            ResponseEntity<String> response = restTemplate.exchange(
                    apiUrl, HttpMethod.POST, entity, String.class);

            if (response.getStatusCode().is2xxSuccessful()) {
                JSONObject responseJson = JSONUtil.parseObj(response.getBody());
                JSONArray choices = responseJson.getJSONArray("choices");
                if (choices != null && choices.size() > 0) {
                    JSONObject choice = choices.getJSONObject(0);
                    JSONObject messageObj = choice.getJSONObject("message");
                    return messageObj.getStr("content");
                }
            } else {
                log.error("The LLM API call failed, status code: {}, response: {}", response.getStatusCode(), response.getBody());
            }
        } catch (Exception e) {
            log.error("Error while calling the LLM service to generate a summary, modelId: {}", modelId, e);
        }

        return SUMMARY_FAILED;
    }

    @Override
    public String generateSummary(String conversation, String promptTemplate) {
        return generateSummary(conversation, promptTemplate, null);
    }

    @Override
    public String generateSummaryWithHistory(String conversation, String historyMemory, String promptTemplate,
            String modelId) {
        if (!isAvailable(modelId)) {
            log.warn("The LLM service is not available, so no summary can be generated");
            return SUMMARY_SERVICE_UNAVAILABLE;
        }

        try {
            // Get the LLM configuration from the console
            ModelConfigEntity llmConfig;
            if (modelId != null && !modelId.trim().isEmpty()) {
                llmConfig = modelConfigService.getModelByIdFromCache(modelId);
            } else {
                llmConfig = getDefaultLLMConfig();
            }

            if (llmConfig == null || llmConfig.getConfigJson() == null) {
                log.error("No usable LLM configuration found, modelId: {}", modelId);
                return SUMMARY_MODEL_NOT_FOUND;
            }

            JSONObject configJson = llmConfig.getConfigJson();
            String baseUrl = getBaseUrl(configJson);
            String model = configJson.getStr("model_name");
            String apiKey = configJson.getStr("api_key");
            if ("ollama".equalsIgnoreCase(configJson.getStr("type"))) {
                // Ollama needs no authentication: if api_key is empty, use "ollama", the same as ollama.py in
                // xiaozhi-server
                if (StringUtils.isBlank(apiKey)) {
                    apiKey = "ollama";
                }
            }

            if (StringUtils.isBlank(baseUrl) || !hasApiKey(apiKey)) {
                log.error("The LLM configuration is incomplete, baseUrl or apiKey is not set");
                return SUMMARY_CONFIG_INCOMPLETE;
            }

            // Build the prompt, including the past memory
            String prompt = (promptTemplate != null ? promptTemplate : DEFAULT_SUMMARY_PROMPT)
                    .replace("{history_memory}", historyMemory != null ? historyMemory : "No past memory")
                    .replace("{conversation}", conversation);

            // Build the request body
            Map<String, Object> requestBody = new HashMap<>();
            requestBody.put("model", model != null ? model : "gpt-3.5-turbo");

            Map<String, Object> message = new HashMap<>();
            message.put("role", "user");
            message.put("content", prompt);

            requestBody.put("messages", List.of(message));
            requestBody.put("temperature", 0.2);
            requestBody.put("max_tokens", 2000);

            // Turn off thinking mode
            applyThinkingDisabled(baseUrl, requestBody);
            applyOpenAiParameters(baseUrl, requestBody);

            // Send the HTTP request
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            headers.set("Authorization", "Bearer " + apiKey);

            HttpEntity<Map<String, Object>> entity = new HttpEntity<>(requestBody, headers);

            // Build the full API URL
            String apiUrl = baseUrl;
            if (!apiUrl.endsWith("/chat/completions")) {
                if (!apiUrl.endsWith("/")) {
                    apiUrl += "/";
                }
                apiUrl += "chat/completions";
            }

            ResponseEntity<String> response = restTemplate.exchange(
                    apiUrl, HttpMethod.POST, entity, String.class);

            if (response.getStatusCode().is2xxSuccessful()) {
                JSONObject responseJson = JSONUtil.parseObj(response.getBody());
                JSONArray choices = responseJson.getJSONArray("choices");
                if (choices != null && choices.size() > 0) {
                    JSONObject choice = choices.getJSONObject(0);
                    JSONObject messageObj = choice.getJSONObject("message");
                    return messageObj.getStr("content");
                }
            } else {
                log.error("The LLM API call failed, status code: {}, response: {}", response.getStatusCode(), response.getBody());
            }
        } catch (Exception e) {
            log.error("Error while calling the LLM service to generate a summary, modelId: {}", modelId, e);
        }

        return SUMMARY_FAILED;
    }

    @Override
    public boolean isAvailable() {
        try {
            ModelConfigEntity defaultLLMConfig = getDefaultLLMConfig();
            if (defaultLLMConfig == null || defaultLLMConfig.getConfigJson() == null) {
                return false;
            }

            JSONObject configJson = defaultLLMConfig.getConfigJson();
            String baseUrl = getBaseUrl(configJson);
            String apiKey = configJson.getStr("api_key");

            // Ollama needs no authentication, so api_key is not required
            boolean ollama = "ollama".equalsIgnoreCase(configJson.getStr("type"));
            return baseUrl != null && !baseUrl.trim().isEmpty() &&
                    (ollama || hasApiKey(apiKey));
        } catch (Exception e) {
            log.error("Error while checking whether the LLM service is available:", e);
            return false;
        }
    }

    @Override
    public boolean isAvailable(String modelId) {
        try {
            if (modelId == null || modelId.trim().isEmpty()) {
                return isAvailable();
            }

            // Get the configuration by model ID
            ModelConfigEntity modelConfig = modelConfigService.getModelByIdFromCache(modelId);
            if (modelConfig == null || modelConfig.getConfigJson() == null) {
                log.warn("The given LLM configuration was not found, modelId: {}", modelId);
                return false;
            }

            JSONObject configJson = modelConfig.getConfigJson();
            String baseUrl = getBaseUrl(configJson);
            String apiKey = configJson.getStr("api_key");

            // Ollama needs no authentication, so api_key is not required
            boolean ollama = "ollama".equalsIgnoreCase(configJson.getStr("type"));
            return baseUrl != null && !baseUrl.trim().isEmpty() &&
                    (ollama || hasApiKey(apiKey));
        } catch (Exception e) {
            log.error("Error while checking whether the LLM service is available, modelId: {}", modelId, e);
            return false;
        }
    }

    /**
     * Get the default LLM configuration from the console
     */
    private ModelConfigEntity getDefaultLLMConfig() {
        try {
            // Get all enabled LLM configurations
            List<ModelConfigEntity> llmConfigs = modelConfigService.getEnabledModelsByType("LLM");
            if (llmConfigs == null || llmConfigs.isEmpty()) {
                return null;
            }

            // Prefer the default configuration. If there is none, return the first enabled one
            for (ModelConfigEntity config : llmConfigs) {
                if (config.getIsDefault() != null && config.getIsDefault() == 1) {
                    return config;
                }
            }

            return llmConfigs.get(0);
        } catch (Exception e) {
            log.error("Error while getting the LLM configuration:", e);
            return null;
        }
    }

    @Override
    public String generateTitle(String conversation, String modelId) {
        if (!isAvailable(modelId)) {
            log.warn("The LLM service is not available, so no title can be generated");
            return null;
        }

        try {
            ModelConfigEntity llmConfig;
            if (modelId != null && !modelId.trim().isEmpty()) {
                llmConfig = modelConfigService.getModelByIdFromCache(modelId);
            } else {
                llmConfig = getDefaultLLMConfig();
            }

            if (llmConfig == null || llmConfig.getConfigJson() == null) {
                log.error("No usable LLM configuration found, modelId: {}", modelId);
                return null;
            }

            JSONObject configJson = llmConfig.getConfigJson();
            String baseUrl = getBaseUrl(configJson);
            String model = configJson.getStr("model_name");
            String apiKey = configJson.getStr("api_key");
            if ("ollama".equalsIgnoreCase(configJson.getStr("type"))) {
                // Ollama needs no authentication: if api_key is empty, use "ollama", the same as ollama.py in
                // xiaozhi-server
                if (StringUtils.isBlank(apiKey)) {
                    apiKey = "ollama";
                }
            }

            if (StringUtils.isBlank(baseUrl) || !hasApiKey(apiKey)) {
                log.error("The LLM configuration is incomplete, baseUrl or apiKey is not set");
                return null;
            }

            String prompt = DEFAULT_TITLE_PROMPT.replace("{conversation}", conversation);

            Map<String, Object> requestBody = new HashMap<>();
            requestBody.put("model", model != null ? model : "gpt-3.5-turbo");

            Map<String, Object> message = new HashMap<>();
            message.put("role", "user");
            message.put("content", prompt);

            requestBody.put("messages", List.of(message));
            requestBody.put("temperature", 0.3);
            requestBody.put("max_tokens", 50);

            // Turn off thinking mode
            applyThinkingDisabled(baseUrl, requestBody);
            applyOpenAiParameters(baseUrl, requestBody);

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            headers.set("Authorization", "Bearer " + apiKey);

            HttpEntity<Map<String, Object>> entity = new HttpEntity<>(requestBody, headers);

            String apiUrl = baseUrl;
            if (!apiUrl.endsWith("/chat/completions")) {
                if (!apiUrl.endsWith("/")) {
                    apiUrl += "/";
                }
                apiUrl += "chat/completions";
            }

            ResponseEntity<String> response = restTemplate.exchange(
                    apiUrl, HttpMethod.POST, entity, String.class);

            if (response.getStatusCode().is2xxSuccessful()) {
                JSONObject responseJson = JSONUtil.parseObj(response.getBody());
                JSONArray choices = responseJson.getJSONArray("choices");
                if (choices != null && choices.size() > 0) {
                    JSONObject choice = choices.getJSONObject(0);
                    JSONObject messageObj = choice.getJSONObject("message");
                    String title = messageObj.getStr("content");
                    if (StringUtils.isNotBlank(title)) {
                        title = title.trim().replaceAll("[，。！？、：；\"【】（）]", "");
                        if (title.length() > 60) {
                            title = title.substring(0, 60);
                        }
                        return title;
                    }
                }
            } else {
                log.error("The LLM API call failed, status code: {}, response: {}", response.getStatusCode(), response.getBody());
            }
        } catch (Exception e) {
            log.error("Error while calling the LLM service to generate a title, modelId: {}", modelId, e);
        }

        return null;
    }
}
