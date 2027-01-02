package xiaozhi.modules.reminder.dto;

import java.time.LocalDate;
import java.util.List;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
@Schema(description = "Settings of a chore, an event, or an alarm")
public class ReminderDTO {
    /** Early reminders can be at most 14 days before */
    public static final int MAX_EARLY_MINUTES = 14 * 24 * 60;

    @NotBlank(message = "Choose a device")
    @Schema(description = "MAC address of the device")
    private String macAddress;

    @NotNull(message = "Choose a kind")
    @Pattern(regexp = "chore|event|alarm", message = "The kind must be chore, event, or alarm")
    private String kind;

    @NotBlank(message = "Enter a title")
    @Size(max = 60, message = "The title can have 60 characters")
    private String title;

    @Size(max = 200, message = "The sentence can have 200 characters")
    @Schema(description = "Own sentence for the announcement")
    private String say;

    @NotNull(message = "Choose a date")
    private LocalDate startDate;

    @NotNull(message = "Choose a time")
    @Pattern(regexp = "([01]\\d|2[0-3]):[0-5]\\d", message = "The time must look like 07:30")
    private String time;

    @Schema(description = "Time zone, such as Europe/Berlin. Without it, the time zone of the server")
    private String timeZone;

    @NotNull(message = "Choose how it repeats")
    @Pattern(regexp = "none|day|week|month|year", message = "The unit must be none, day, week, month, or year")
    private String repeatUnit;

    @NotNull(message = "Enter the interval")
    @Min(value = 1, message = "The interval must be 1 to 99")
    @Max(value = 99, message = "The interval must be 1 to 99")
    private Integer repeatInterval = 1;

    @Schema(description = "Days of the week for the unit week. 0 is Sunday. Without them, the day of the first date")
    @Size(max = 7, message = "A week has 7 days")
    private List<@NotNull @Min(0) @Max(6) Integer> repeatDays;

    @Schema(description = "Last possible date")
    private LocalDate endDate;

    @Min(value = 1, message = "The number of dates must be 1 to 999")
    @Max(value = 999, message = "The number of dates must be 1 to 999")
    private Integer endCount;

    @Schema(description = "Early reminders in minutes before the time")
    @Size(max = 5, message = "There can be 5 early reminders")
    private List<@NotNull @Min(value = 1, message = "An early reminder must be at least 1 minute before") @Max(value = MAX_EARLY_MINUTES, message = "An early reminder can be at most 14 days before") Integer> earlyMinutes;

    @NotNull(message = "Enter the minutes between the reminders")
    @Min(value = 1, message = "The minutes between the reminders must be 1 to 120")
    @Max(value = 120, message = "The minutes between the reminders must be 1 to 120")
    private Integer againMinutes;

    @NotNull(message = "Enter the number of repeated reminders")
    @Min(value = 0, message = "The number of repeated reminders must be 0 to 20")
    @Max(value = 20, message = "The number of repeated reminders must be 0 to 20")
    @Schema(description = "Number of repeated reminders, 0 for none")
    private Integer againTimes;
}
