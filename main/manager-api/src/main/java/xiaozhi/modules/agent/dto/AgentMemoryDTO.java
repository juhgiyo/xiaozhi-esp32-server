package xiaozhi.modules.agent.dto;

import java.io.Serializable;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

/**
 * DTO for updating the agent memory
 */
@Data
@Schema(description = "Agent memory to update")
public class AgentMemoryDTO implements Serializable {
    private static final long serialVersionUID = 1L;

    @Schema(description = "Summary memory", example = "Build a dynamic memory network that can grow. Keep the key information in limited space and track how it changes\n" +
            "Summarize the important information about the user from the conversation, so future conversations can be more personal", requiredMode = Schema.RequiredMode.NOT_REQUIRED)
    private String summaryMemory;
}
