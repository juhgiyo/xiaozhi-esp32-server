package xiaozhi.modules.reminder.controller;

import java.util.List;

import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.AllArgsConstructor;
import xiaozhi.common.utils.Result;
import xiaozhi.modules.reminder.dto.ReminderServerDTO;
import xiaozhi.modules.reminder.service.ReminderService;
import xiaozhi.modules.reminder.vo.ReminderOccurrenceVO;

/** For the Python server. Paths under /config need the server key */
@Tag(name = "Reminders for the Python server")
@RestController
@RequestMapping("/config/reminder")
@AllArgsConstructor
public class ReminderServerController {
    private static final int DEFAULT_MINUTES = 10;

    private final ReminderService reminderService;

    @PostMapping("/due")
    @Operation(summary = "Get what the device must announce now")
    public Result<List<ReminderOccurrenceVO>> due(@Valid @RequestBody ReminderServerDTO dto) {
        return new Result<List<ReminderOccurrenceVO>>()
                .ok(reminderService.due(dto.getMacAddress(), System.currentTimeMillis()));
    }

    @PostMapping("/announced")
    @Operation(summary = "Report that announcements started to play")
    public Result<Void> announced(@Valid @RequestBody ReminderServerDTO dto) {
        if (dto.getIds() != null) {
            reminderService.announced(dto.getMacAddress(), dto.getIds(), System.currentTimeMillis());
        }
        return new Result<>();
    }

    @PostMapping("/open")
    @Operation(summary = "Get the reminders of today that the user can still confirm")
    public Result<List<ReminderOccurrenceVO>> open(@Valid @RequestBody ReminderServerDTO dto) {
        return new Result<List<ReminderOccurrenceVO>>()
                .ok(reminderService.open(dto.getMacAddress(), System.currentTimeMillis()));
    }

    @PostMapping("/answer")
    @Operation(summary = "Report the answer of the user. Returns false if the reminder is not open")
    public Result<Boolean> answer(@Valid @RequestBody ReminderServerDTO dto) {
        int minutes = dto.getMinutes() == null ? DEFAULT_MINUTES : dto.getMinutes();
        return new Result<Boolean>().ok(reminderService.answer(dto.getMacAddress(), dto.getId(),
                Boolean.TRUE.equals(dto.getDone()), minutes, System.currentTimeMillis()));
    }
}
