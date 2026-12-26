package xiaozhi.modules.agent.dto;

import java.util.Date;
import java.util.List;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;
import xiaozhi.modules.agent.dto.AgentTagDTO;

/**
 * Agent data transfer object
 * Passes agent data between the service layer and the controller layer
 */
@Data
@Schema(description = "Agent")
public class AgentDTO {
    @Schema(description = "Agent code", example = "AGT_1234567890")
    private String id;

    @Schema(description = "Agent name", example = "Customer service assistant")
    private String agentName;

    @Schema(description = "TTS model name", example = "tts_model_01")
    private String ttsModelName;

    @Schema(description = "Voice name", example = "voice_01")
    private String ttsVoiceName;

    @Schema(description = "LLM name", example = "llm_model_01")
    private String llmModelName;

    @Schema(description = "Vision model name", example = "vllm_model_01")
    private String vllmModelName;

    @Schema(description = "Memory model ID", example = "mem_model_01")
    private String memModelId;

    @Schema(description = "Role prompt", example = "You are a professional customer service assistant who answers questions and helps users")
    private String systemPrompt;

    @Schema(description = "Summary memory", example = "Build a dynamic memory network that can grow. Keep the key information in limited space and track how it changes\n" +
            "Summarize the important information about the user from the conversation, so future conversations can be more personal", requiredMode = Schema.RequiredMode.NOT_REQUIRED)
    private String summaryMemory;

    @Schema(description = "Last connection time", example = "2024-03-20 10:00:00")
    private Date lastConnectedAt;

    @Schema(description = "Number of devices", example = "10")
    private Integer deviceCount;

    @Schema(description = "List of tags")
    private List<AgentTagDTO> tags;
}
