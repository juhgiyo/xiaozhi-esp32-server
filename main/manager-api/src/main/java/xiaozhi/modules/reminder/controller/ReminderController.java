package xiaozhi.modules.reminder.controller;

import java.time.LocalDate;
import java.util.List;

import org.apache.shiro.authz.annotation.RequiresPermissions;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.AllArgsConstructor;
import xiaozhi.common.exception.ErrorCode;
import xiaozhi.common.exception.RenException;
import xiaozhi.common.utils.Result;
import xiaozhi.modules.reminder.dto.ReminderDTO;
import xiaozhi.modules.reminder.service.ReminderService;
import xiaozhi.modules.reminder.vo.ReminderOccurrenceVO;
import xiaozhi.modules.reminder.vo.ReminderVO;
import xiaozhi.modules.security.user.SecurityUser;

@Tag(name = "Reminders", description = "Chores, events, and alarms")
@RestController
@RequestMapping("/reminder")
@AllArgsConstructor
public class ReminderController {
    private final ReminderService reminderService;

    @GetMapping
    @Operation(summary = "Get the reminders, of one device or of all")
    @RequiresPermissions("sys:role:normal")
    public Result<List<ReminderVO>> list(@RequestParam(required = false) String macAddress) {
        return new Result<List<ReminderVO>>().ok(reminderService.list(SecurityUser.getUserId(), macAddress, now()));
    }

    @PostMapping
    @Operation(summary = "Add a reminder")
    @RequiresPermissions("sys:role:normal")
    public Result<ReminderVO> create(@Valid @RequestBody ReminderDTO dto) {
        return new Result<ReminderVO>().ok(reminderService.create(SecurityUser.getUserId(), dto, now()));
    }

    @PutMapping("/{id}")
    @Operation(summary = "Change a reminder")
    @RequiresPermissions("sys:role:normal")
    public Result<ReminderVO> update(@PathVariable String id, @Valid @RequestBody ReminderDTO dto) {
        return new Result<ReminderVO>().ok(reminderService.update(SecurityUser.getUserId(), id, dto, now()));
    }

    @PostMapping("/preview")
    @Operation(summary = "Get the next dates of settings that are not saved yet")
    @RequiresPermissions("sys:role:normal")
    public Result<List<LocalDate>> preview(@Valid @RequestBody ReminderDTO dto) {
        return new Result<List<LocalDate>>().ok(reminderService.preview(dto, now()));
    }

    @PutMapping("/{id}/enabled/{enabled}")
    @Operation(summary = "Pause or continue a reminder")
    @RequiresPermissions("sys:role:normal")
    public Result<Void> setEnabled(@PathVariable String id, @PathVariable boolean enabled) {
        reminderService.setEnabled(SecurityUser.getUserId(), id, enabled, now());
        return new Result<>();
    }

    @DeleteMapping("/{id}")
    @Operation(summary = "Delete a reminder")
    @RequiresPermissions("sys:role:normal")
    public Result<Void> delete(@PathVariable String id) {
        reminderService.delete(SecurityUser.getUserId(), id, now());
        return new Result<>();
    }

    @PostMapping("/{id}/restore")
    @Operation(summary = "Bring a deleted reminder back, within a day")
    @RequiresPermissions("sys:role:normal")
    public Result<Void> restore(@PathVariable String id) {
        reminderService.restore(SecurityUser.getUserId(), id, now());
        return new Result<>();
    }

    @GetMapping("/day/{date}")
    @Operation(summary = "Get the reminders of one day with their status")
    @RequiresPermissions("sys:role:normal")
    public Result<List<ReminderOccurrenceVO>> day(
            @PathVariable @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date,
            @RequestParam(required = false) String macAddress) {
        return new Result<List<ReminderOccurrenceVO>>()
                .ok(reminderService.day(SecurityUser.getUserId(), macAddress, date, now()));
    }

    @PutMapping("/{id}/day/{date}/{status}")
    @Operation(summary = "Mark one date as done or skipped, or as pending to undo this")
    @RequiresPermissions("sys:role:normal")
    public Result<Void> setStatus(@PathVariable String id,
            @PathVariable @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date, @PathVariable String status) {
        if (!List.of("done", "skipped", "pending").contains(status)) {
            throw new RenException(ErrorCode.PARAM_VALIDATE_FAILED, "status");
        }
        reminderService.setStatus(SecurityUser.getUserId(), id, date, status, now());
        return new Result<>();
    }

    private static long now() {
        return System.currentTimeMillis();
    }
}
