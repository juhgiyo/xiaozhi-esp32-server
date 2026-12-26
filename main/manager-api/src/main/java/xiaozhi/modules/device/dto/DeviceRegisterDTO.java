package xiaozhi.modules.device.dto;

import java.io.Serializable;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Getter;
import lombok.Setter;

/**
 * Registration information of a device
 * 
 * @author zjy
 * @since 2025-3-28
 */
@Setter
@Getter
@Schema(description = "Registration information of a device")
public class DeviceRegisterDTO implements Serializable {

    @Schema(description = "MAC address")
    private String macAddress;

}