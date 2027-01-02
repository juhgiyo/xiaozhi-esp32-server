package xiaozhi.modules.reminder.vo;

import java.time.LocalDate;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

@Data
@Schema(description = "One date of a reminder")
public class ReminderOccurrenceVO {
    @Schema(description = "ID of this date. Empty if it is still far away")
    private String id;
    private String reminderId;
    private String kind;
    private String title;
    private String say;
    private LocalDate date;
    private String time;
    @Schema(description = "pending, announced, done, skipped, or missed")
    private String status;
    @Schema(description = "Whether an announcement now is an early one")
    private Boolean early;
    @Schema(description = "Minutes until the planned time, negative after it")
    private Integer minutesLeft;
    @Schema(description = "Number of announcements so far, without early ones")
    private Integer announcedTimes;
}
