package xiaozhi.modules.reminder.dto;

import java.util.List;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import lombok.Data;

@Data
@Schema(description = "Request of the Python server about the reminders of a device")
public class ReminderServerDTO {
    @NotBlank
    private String macAddress;
    @Schema(description = "The dates that were announced")
    private List<String> ids;
    @Schema(description = "The date that the user answered")
    private String id;
    @Schema(description = "Whether it is done. Otherwise the user wants another reminder")
    private Boolean done;
    @Schema(description = "Minutes until the other reminder")
    private Integer minutes;
}
