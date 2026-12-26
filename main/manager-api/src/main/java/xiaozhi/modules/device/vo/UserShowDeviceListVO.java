package xiaozhi.modules.device.vo;

import java.util.Date;

import com.fasterxml.jackson.annotation.JsonFormat;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

@Data
@Schema(description = "VO for the list of devices shown to a user")
public class UserShowDeviceListVO {

    @Schema(description = "App version")
    private String appVersion;

    @Schema(description = "Name of the user the device is bound to")
    private String bindUserName;

    @Schema(description = "Device model")
    private String deviceType;

    @Schema(description = "Device model (board)")
    private String board;

    @Schema(description = "Unique ID of the device")
    private String id;

    @Schema(description = "MAC address")
    private String macAddress;

    @Schema(description = "Device alias")
    private String alias;

    @Schema(description = "Automatic update switch (0: off, 1: on)")
    private Integer autoUpdate;

    @Schema(description = "Time of the last conversation")
    private String recentChatTime;

    @Schema(description = "Timestamp of the last connection (milliseconds)", type = "string", example = "1783689702000")
    private Long lastConnectedAtTimestamp;

    @Schema(description = "Timestamp of the binding (milliseconds)", type = "string", example = "1783689702000")
    private Long createDateTimestamp;

    @Schema(description = "Binding time (kept for compatibility, use createDateTimestamp instead)", deprecated = true)
    @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd HH:mm:ss", timezone = "UTC")
    private Date createDate;

}
