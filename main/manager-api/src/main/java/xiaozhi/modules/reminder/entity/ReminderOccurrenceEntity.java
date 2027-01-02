package xiaozhi.modules.reminder.entity;

import java.time.LocalDate;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;

import lombok.Data;

/** One date of a reminder. The columns are described in the changelog 202701021000.sql */
@Data
@TableName("ai_reminder_occurrence")
public class ReminderOccurrenceEntity {
    /** Waits for its announcements or for an answer */
    public static final String PENDING = "pending";
    /** Announced, and the reminder does not ask again */
    public static final String ANNOUNCED = "announced";
    public static final String DONE = "done";
    public static final String SKIPPED = "skipped";
    public static final String MISSED = "missed";

    @TableId(type = IdType.ASSIGN_UUID)
    private String id;
    private String reminderId;
    @TableField("`date`")
    private LocalDate date;
    private Long plannedAt;
    private String status;
    private Long nextAt;
    private Integer announcedTimes;
    private Long announcedAt;
    private Long closedAt;
}
