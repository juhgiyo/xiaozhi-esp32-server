package xiaozhi.modules.config.dto;

import java.util.Map;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

@Data
@Schema(description = "DTO for getting the model configuration of an agent")
public class AgentModelsDTO {

    @NotBlank(message = "The device MAC address cannot be empty")
    @Schema(description = "MAC address of the device")
    private String macAddress;

    @NotBlank(message = "The client ID cannot be empty")
    @Schema(description = "Client ID")
    private String clientId;

    @NotNull(message = "The models already loaded by the client cannot be empty")
    @Schema(description = "Models already loaded by the client")
    private Map<String, String> selectedModule;
}