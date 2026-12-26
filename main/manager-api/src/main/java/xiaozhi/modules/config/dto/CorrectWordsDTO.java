package xiaozhi.modules.config.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import lombok.Data;

@Data
@Schema(description = "DTO for getting the replacement words of an agent")
public class CorrectWordsDTO {

    @NotBlank(message = "The device MAC address cannot be empty")
    @Schema(description = "MAC address of the device")
    private String macAddress;
}
