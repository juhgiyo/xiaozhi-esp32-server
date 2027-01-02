package xiaozhi.modules.reminder.vo;

import java.time.LocalDate;
import java.util.List;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;
import lombok.EqualsAndHashCode;
import xiaozhi.modules.reminder.dto.ReminderDTO;

@Data
@EqualsAndHashCode(callSuper = true)
@Schema(description = "A reminder with its next dates")
public class ReminderVO extends ReminderDTO {
    private String id;
    private Boolean enabled;
    @Schema(description = "The next dates, at most 3")
    private List<LocalDate> nextDates;
}
