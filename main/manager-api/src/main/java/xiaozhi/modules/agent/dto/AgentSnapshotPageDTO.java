package xiaozhi.modules.agent.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

@Data
@Schema(description = "Parameters of the paged agent snapshot query")
public class AgentSnapshotPageDTO {
    @Schema(description = "Current page number, starting at 1", example = "1")
    private Integer page = 1;

    @Schema(description = "Number of records per page", example = "10")
    private Integer limit = 10;

    @Schema(description = "Version anchor. Only snapshots with this version number or lower are returned", example = "20")
    private Integer maxVersionNo;

    public int pageOrDefault() {
        return page == null || page < 1 ? 1 : page;
    }

    public int limitOrDefault() {
        if (limit == null || limit < 1) {
            return 10;
        }
        return limit;
    }
}
