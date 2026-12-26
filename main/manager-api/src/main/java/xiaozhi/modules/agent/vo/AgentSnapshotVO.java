package xiaozhi.modules.agent.vo;

import java.util.Date;
import java.util.List;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;
import xiaozhi.modules.agent.dto.AgentSnapshotDataDTO;

@Data
@Schema(description = "Agent configuration snapshot")
public class AgentSnapshotVO {
    private String id;
    private String agentId;
    @Schema(description = "Owner user ID: the owner of the agent this snapshot belongs to")
    private Long userId;
    private Integer versionNo;
    private List<String> changedFields;
    private List<String> fieldOrder;
    private String source;
    @Schema(description = "ID of the snapshot this one was restored from. Only set on versions created by a restore")
    private String restoreFromSnapshotId;
    @Schema(description = "Version number this one was restored from. Only set on versions created by a restore")
    private Integer restoreFromVersionNo;
    @Schema(description = "Creator: the user whose action wrote this snapshot")
    private Long creator;
    private Date createdAt;
    private AgentSnapshotDataDTO snapshotData;
    private AgentSnapshotDataDTO afterSnapshotData;
    @Schema(description = "Masked current configuration for the restore preview. Only set by the details endpoint")
    private AgentSnapshotDataDTO currentSnapshotData;
    @Schema(description = "State fingerprint of the current configuration for the restore preview. Only set by the details endpoint")
    private String currentStateToken;
}
