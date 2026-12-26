package xiaozhi.modules.device.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import lombok.Data;

@Data
@Schema(description = "Update an alias in the device address book")
public class DeviceAddressBookAliasDTO {

    @NotBlank(message = "The MAC address cannot be empty")
    @Schema(description = "MAC address of this device")
    private String macAddress;

    @NotBlank(message = "The target MAC address cannot be empty")
    @Schema(description = "MAC address of the other device")
    private String targetMac;

    @Schema(description = "The name I use for the other device")
    private String alias;
}