package xiaozhi.modules.agent.dto;

import java.io.Serializable;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import lombok.Data;

/**
 * DTO for creating an agent
 * Only used to add an agent. It has no id, agentCode, or sort field, because the system generates them or sets
 * their defaults
 */
@Data
@Schema(description = "Agent to create")
public class AgentCreateDTO implements Serializable {
    private static final long serialVersionUID = 1L;

    @Schema(description = "Agent name", example = "Customer service assistant")
    @NotBlank(message = "The agent name cannot be empty")
    private String agentName;
}