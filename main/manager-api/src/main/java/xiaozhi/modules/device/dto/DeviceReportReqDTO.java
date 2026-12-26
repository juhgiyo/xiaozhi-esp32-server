package xiaozhi.modules.device.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Getter;
import lombok.Setter;

import java.io.Serializable;
import java.util.List;

@Setter
@Getter
@Schema(description = "Request body with the firmware information reported by a device")
public class DeviceReportReqDTO implements Serializable {
    private static final long serialVersionUID = 1L;
    // Entity properties
    @Schema(description = "Firmware version of the board")
    private Integer version;

    @Schema(description = "Flash size in bytes")
    @JsonProperty("flash_size")
    private Integer flashSize;

    @Schema(description = "Minimum free heap memory in bytes")
    @JsonProperty("minimum_free_heap_size")
    private Integer minimumFreeHeapSize;

    @Schema(description = "MAC address of the device")
    @JsonProperty("mac_address")
    private String macAddress;

    @Schema(description = "Unique device ID (UUID)")
    private String uuid;

    @Schema(description = "Chip model name")
    @JsonProperty("chip_model_name")
    private String chipModelName;

    @Schema(description = "Chip details")
    @JsonProperty("chip_info")
    private ChipInfo chipInfo;

    @Schema(description = "Application information")
    private Application application;

    @Schema(description = "Partition table")
    @JsonProperty("partition_table")
    private List<Partition> partitionTable;

    @Schema(description = "Information about the running OTA partition")
    private OtaInfo ota;

    @Schema(description = "Board configuration")
    private BoardInfo board;

    // endregion

    @Getter
    @Setter
    @Schema(description = "Chip information")
    public static class ChipInfo {
        @Schema(description = "Chip model code")
        private Integer model;

        @Schema(description = "Number of cores")
        private Integer cores;

        @Schema(description = "Hardware revision")
        private Integer revision;

        @Schema(description = "Chip feature flags")
        private Integer features;
    }

    @Getter
    @Setter
    @Schema(description = "Build information of the board")
    public static class Application {
        @Schema(description = "Name")
        private String name;

        @Schema(description = "Application version")
        private String version;

        @Schema(description = "Build time (UTC, ISO format)")
        @JsonProperty("compile_time")
        private String compileTime;

        @Schema(description = "ESP-IDF version")
        @JsonProperty("idf_version")
        private String idfVersion;

        @Schema(description = "SHA256 checksum of the ELF file")
        @JsonProperty("elf_sha256")
        private String elfSha256;
    }

    @Getter
    @Setter
    @Schema(description = "Partition information")
    public static class Partition {
        @Schema(description = "Partition label")
        private String label;

        @Schema(description = "Partition type")
        private Integer type;

        @Schema(description = "Subtype")
        private Integer subtype;

        @Schema(description = "Start address")
        private Integer address;

        @Schema(description = "Partition size")
        private Integer size;
    }

    @Getter
    @Setter
    @Schema(description = "OTA information")
    public static class OtaInfo {
        @Schema(description = "Current OTA label")
        private String label;
    }

    @Getter
    @Setter
    @Schema(description = "Connection and network information of the board")
    public static class BoardInfo {
        @Schema(description = "Board type")
        private String type;

        @Schema(description = "SSID of the connected Wi-Fi network")
        private String ssid;

        @Schema(description = "Wi-Fi signal strength (RSSI)")
        private Integer rssi;

        @Schema(description = "Wi-Fi channel")
        private Integer channel;

        @Schema(description = "IP address")
        private String ip;

        @Schema(description = "MAC address")
        private String mac;
    }
}
