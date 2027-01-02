package xiaozhi.modules.reminder.task;

import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import lombok.AllArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import xiaozhi.modules.reminder.service.ReminderService;

/** Prepares the next dates of the reminders and closes the ones that nobody confirmed */
@Slf4j
@Component
@AllArgsConstructor
public class ReminderTask {
    private final ReminderService reminderService;

    @Scheduled(initialDelay = 10_000, fixedDelay = 60_000)
    public void run() {
        try {
            reminderService.tick(System.currentTimeMillis());
        } catch (Exception e) {
            log.error("Failed to prepare the reminders", e);
        }
    }
}
