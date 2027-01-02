package xiaozhi.modules.reminder.service;

import java.time.LocalDate;
import java.util.List;

import xiaozhi.modules.reminder.dto.ReminderDTO;
import xiaozhi.modules.reminder.vo.ReminderOccurrenceVO;
import xiaozhi.modules.reminder.vo.ReminderVO;

/**
 * Chores, events, and alarms. All methods that take a user only see and change the reminders of this user. {@code now}
 * is in milliseconds since 1970
 */
public interface ReminderService {

    /**
     * What the device needs to know: seconds until the next announcement, whether an alarm rings then, and seconds
     * until the alarms of the next day
     */
    record Upcoming(String kind, Long inSeconds, boolean ring, List<Long> alarms) {
    }

    List<ReminderVO> list(Long userId, String macAddress, long now);

    ReminderVO create(Long userId, ReminderDTO dto, long now);

    ReminderVO update(Long userId, String id, ReminderDTO dto, long now);

    /** The next dates of settings that are not saved yet */
    List<LocalDate> preview(ReminderDTO dto, long now);

    void setEnabled(Long userId, String id, boolean enabled, long now);

    /** The reminder can be restored for a day */
    void delete(Long userId, String id, long now);

    void restore(Long userId, String id, long now);

    void deleteByUserId(Long userId);

    /** All reminders of a device on one day */
    List<ReminderOccurrenceVO> day(Long userId, String macAddress, LocalDate date, long now);

    /** Mark one date as done or skipped, or as pending to undo this */
    void setStatus(Long userId, String id, LocalDate date, String status, long now);

    Upcoming upcoming(String macAddress, long now);

    /** What the device must announce now */
    List<ReminderOccurrenceVO> due(String macAddress, long now);

    /** Call this when the announcement starts to play. It plans the next one */
    void announced(String macAddress, List<String> occurrenceIds, long now);

    /** Reminders of today that can still be confirmed or postponed */
    List<ReminderOccurrenceVO> open(String macAddress, long now);

    /** The user said that it is done, or asked for a reminder in some minutes */
    boolean answer(String macAddress, String occurrenceId, boolean done, int minutes, long now);

    /** Regular work: prepare the next dates, and close what nobody confirmed */
    void tick(long now);
}
