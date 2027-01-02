package xiaozhi.modules.reminder.controller;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.AllArgsConstructor;
import xiaozhi.modules.device.service.DeviceService;
import xiaozhi.modules.reminder.service.ReminderService;

/** For the device, which asks about once a minute. It gets times only, never what a reminder is about */
@Tag(name = "Reminders for the device")
@RestController
@RequestMapping("/ota/reminders")
@AllArgsConstructor
public class ReminderDeviceController {
    private final ReminderService reminderService;
    private final DeviceService deviceService;

    @GetMapping
    @Operation(summary = "Get the seconds until the next announcement and until the next alarms")
    public ResponseEntity<Map<String, Object>> upcoming(@RequestHeader("Device-Id") String macAddress,
            @RequestHeader(value = "Client-Id", required = false) String clientId,
            @RequestHeader(value = "Authorization", required = false) String authorization) {
        if (!deviceService.isDeviceTokenValid(authorization, clientId, macAddress)) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).build();
        }
        ReminderService.Upcoming upcoming = reminderService.upcoming(macAddress, System.currentTimeMillis());
        Map<String, Object> body = new HashMap<>();
        if (upcoming.inSeconds() != null) {
            // As int, because this server writes long values as text
            body.put("next", Map.of("kind", upcoming.kind(), "in_seconds",
                    upcoming.inSeconds().intValue(), "ring", upcoming.ring()));
        }
        List<Integer> alarms = upcoming.alarms().stream().map(Long::intValue).toList();
        body.put("alarms", alarms);
        return ResponseEntity.ok(body);
    }
}
