package xiaozhi.modules.reminder.entity;

import java.time.LocalDate;
import java.util.Date;

import com.baomidou.mybatisplus.annotation.FieldFill;
import com.baomidou.mybatisplus.annotation.FieldStrategy;
import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;

import lombok.Data;

/** A chore, an event, or an alarm. The columns are described in the changelog 202701021000.sql */
@Data
@TableName("ai_reminder")
public class ReminderEntity {
    @TableId(type = IdType.ASSIGN_UUID)
    private String id;
    private Long userId;
    private String macAddress;
    private String kind;
    private String title;
    @TableField(updateStrategy = FieldStrategy.ALWAYS)
    private String say;
    private LocalDate startDate;
    @TableField("`time`")
    private String time;
    private String timeZone;
    private String repeatUnit;
    private Integer repeatInterval;
    @TableField(updateStrategy = FieldStrategy.ALWAYS)
    private String repeatDays;
    @TableField(updateStrategy = FieldStrategy.ALWAYS)
    private LocalDate endDate;
    @TableField(updateStrategy = FieldStrategy.ALWAYS)
    private Integer endCount;
    @TableField(updateStrategy = FieldStrategy.ALWAYS)
    private String earlyMinutes;
    private Integer againMinutes;
    private Integer againTimes;
    private Boolean enabled;
    private Long validFrom;
    @TableField(updateStrategy = FieldStrategy.ALWAYS)
    private Long deletedAt;
    @TableField(fill = FieldFill.INSERT)
    private Long creator;
    @TableField(fill = FieldFill.INSERT)
    private Date createDate;
    @TableField(fill = FieldFill.UPDATE)
    private Long updater;
    @TableField(fill = FieldFill.UPDATE)
    private Date updateDate;
}
