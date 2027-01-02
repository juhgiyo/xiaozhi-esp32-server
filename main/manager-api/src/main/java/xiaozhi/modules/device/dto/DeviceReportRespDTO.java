package xiaozhi.modules.device.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;
import lombok.Getter;
import lombok.Setter;

@Data
@Schema(description = "Response to the OTA version check of a device, including the activation code request")
public class DeviceReportRespDTO {
    @Schema(description = "Server time")
    private ServerTime server_time;

    @Schema(description = "Activation code")
    private Activation activation;

    @Schema(description = "Error message")
    private String error;

    @Schema(description = "Firmware version information")
    private Firmware firmware;

    @Schema(description = "WebSocket settings")
    private Websocket websocket;

    @Schema(description = "MQTT gateway settings")
    private MQTT mqtt;

    @Schema(description = "Reminder settings")
    private Reminders reminders;

    @Getter
    @Setter
    public static class Firmware {
        @Schema(description = "Version number")
        private String version;
        @Schema(description = "Download address")
        private String url;
    }

    public static DeviceReportRespDTO createError(String message) {
        DeviceReportRespDTO resp = new DeviceReportRespDTO();
        resp.setError(message);
        return resp;
    }

    @Setter
    @Getter
    public static class Activation {
        @Schema(description = "Activation code")
        private String code;

        @Schema(description = "Activation code information: the activation address")
        private String message;

        @Schema(description = "Challenge code")
        private String challenge;
    }

    @Getter
    @Setter
    public static class ServerTime {
        @Schema(description = "Timestamp")
        private Long timestamp;

        @Schema(description = "Time zone")
        private String timeZone;

        @Schema(description = "Time zone offset in minutes")
        private Integer timezone_offset;
    }

    @Getter
    @Setter
    public static class Websocket {
        @Schema(description = "WebSocket server address")
        private String url;
        @Schema(description = "WebSocket authentication token")
        private String token;
    }

    @Getter
    @Setter
    public static class Reminders {
        @Schema(description = "Address where the device asks for its next reminder")
        private String url;
    }

    @Getter
    @Setter
    public static class MQTT {
        @Schema(description = "MQTT endpoint")
        private String endpoint;
        @Schema(description = "Unique ID of the MQTT client")
        private String client_id;
        @Schema(description = "MQTT username")
        private String username;
        @Schema(description = "MQTT password")
        private String password;
        @Schema(description = "Topic that the ESP32 publishes to")
        private String publish_topic;
        @Schema(description = "Topic that the ESP32 subscribes to")
        private String subscribe_topic;
    }
}