package xiaozhi.modules.agent.dto;

import java.io.Serializable;
import java.math.BigDecimal;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.fasterxml.jackson.core.type.TypeReference;
import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;
import xiaozhi.common.utils.JsonUtils;

/**
 * DTO for updating an agent
 * The id field is required and identifies the agent to update
 * All other fields are optional, and only the ones provided are updated
 */
@Data
@Schema(description = "Agent to update")
public class AgentUpdateDTO implements Serializable {
    private static final long serialVersionUID = 1L;

    @Schema(description = "Agent code", example = "AGT_1234567890", nullable = true)
    private String agentCode;

    @Schema(description = "Agent name", example = "Customer service assistant", nullable = true)
    private String agentName;

    @Schema(description = "ASR model ID", example = "asr_model_02", nullable = true)
    private String asrModelId;

    @Schema(description = "VAD model ID", example = "vad_model_02", nullable = true)
    private String vadModelId;

    @Schema(description = "LLM ID", example = "llm_model_02", nullable = true)
    private String llmModelId;

    @Schema(description = "Small model ID", example = "slm_model_02", nullable = true)
    private String slmModelId;

    @Schema(description = "VLLM ID", example = "vllm_model_02", requiredMode = Schema.RequiredMode.NOT_REQUIRED)
    private String vllmModelId;

    @Schema(description = "TTS model ID", example = "tts_model_02", requiredMode = Schema.RequiredMode.NOT_REQUIRED)
    private String ttsModelId;

    @Schema(description = "Voice ID", example = "voice_02", nullable = true)
    private String ttsVoiceId;

    @Schema(description = "Voice language", example = "Mandarin", nullable = true)
    private String ttsLanguage;

    @Schema(description = "TTS volume", example = "50", nullable = true)
    private Integer ttsVolume;

    @Schema(description = "TTS speed", example = "50", nullable = true)
    private Integer ttsRate;

    @Schema(description = "TTS pitch", example = "50", nullable = true)
    private Integer ttsPitch;

    @Schema(description = "Memory model ID", example = "mem_model_02", nullable = true)
    private String memModelId;

    @Schema(description = "Intent model ID", example = "intent_model_02", nullable = true)
    private String intentModelId;

    @Schema(description = "Plugin function information", nullable = true)
    private List<FunctionInfo> functions;

    @Schema(description = "Role prompt", example = "You are a professional customer service assistant who answers questions and helps users", nullable = true)
    private String systemPrompt;

    @Schema(description = "Summary memory", example = "Build a dynamic memory network that can grow. Keep the key information in limited space and track how it changes\n"
            + "Summarize the important information about the user from the conversation, so future conversations can be more personal", nullable = true)
    private String summaryMemory;

    @Schema(description = "Chat history setting (0: do not record, 1: text only, 2: text and audio)", example = "3", nullable = true)
    private Integer chatHistoryConf;

    @Schema(description = "Language code", example = "zh_CN", nullable = true)
    private String langCode;

    @Schema(description = "Interaction language", example = "Chinese", nullable = true)
    private String language;

    @Schema(description = "Original names of the tools turned off for the MCP access point. Leave it out to change nothing. An empty array turns all tools back on", nullable = true)
    private List<String> mcpEndpointDisabledTools;

    @Schema(description = "Tools turned off for each shared MCP service. Leave it out to change nothing. An empty object turns all tools back on")
    private Map<String, List<String>> mcpServerDisabledTools;

    public void setMcpServerDisabledTools(Map<String, ?> value) {
        mcpServerDisabledTools = SharedMcpDisabledTools.normalize(value);
    }

    @Schema(description = "Sort order", example = "1", nullable = true)
    private Integer sort;

    @Schema(description = "Context source settings", nullable = true)
    private List<ContextProviderDTO> contextProviders;

    @Schema(description = "List of replacement word file IDs", nullable = true)
    private List<String> correctWordFileIds;

    @Schema(description = "List of tag names", nullable = true)
    private List<String> tagNames;

    @Schema(description = "List of tag IDs", nullable = true)
    private List<String> tagIds;

    @Data
    @Schema(description = "Plugin function information")
    public static class FunctionInfo implements Serializable {
        private static final TypeReference<HashMap<String, Object>> PARAM_INFO_TYPE = new TypeReference<>() {
        };

        @Schema(description = "Plugin ID", example = "plugin_01")
        private String pluginId;

        @Schema(description = "Function parameters", nullable = true)
        private HashMap<String, Object> paramInfo = new HashMap<>();

        public void setParamInfo(Object paramInfo) {
            this.paramInfo = normalizeParamInfo(paramInfo);
        }

        private static HashMap<String, Object> normalizeParamInfo(Object paramInfo) {
            if (paramInfo == null) {
                return new HashMap<>();
            }
            if (paramInfo instanceof String value) {
                if (value.trim().isEmpty()) {
                    return new HashMap<>();
                }
                return JsonUtils.parseObject(value, PARAM_INFO_TYPE);
            }
            if (paramInfo instanceof Map<?, ?> value) {
                HashMap<String, Object> normalized = new HashMap<>();
                value.forEach((key, val) -> {
                    if (key != null) {
                        normalized.put(String.valueOf(key), val);
                    }
                });
                return normalized;
            }
            return JsonUtils.parseObject(JsonUtils.toJsonString(paramInfo), PARAM_INFO_TYPE);
        }

        private static final long serialVersionUID = 1L;
    }
}
