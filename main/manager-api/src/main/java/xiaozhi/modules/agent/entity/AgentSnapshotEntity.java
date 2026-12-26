package xiaozhi.modules.agent.entity;

import java.util.Date;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

@Data
@TableName("ai_agent_snapshot")
@Schema(description = "Agent configuration snapshot")
public class AgentSnapshotEntity {

    @TableId(type = IdType.ASSIGN_UUID)
    @Schema(description = "Snapshot ID")
    private String id;

    @Schema(description = "Agent ID")
    private String agentId;

    @Schema(description = "ID of the owner")
    private Long userId;

    @Schema(description = "Version number")
    private Integer versionNo;

    @Schema(description = "Snapshot data in JSON")
    private String snapshotData;

    @Schema(description = "Changed fields in JSON")
    private String changedFields;

    @Schema(description = "Source of the snapshot")
    private String source;

    @Schema(description = "ID of the snapshot this one was restored from")
    private String restoreFromSnapshotId;

    @Schema(description = "Version number of the snapshot this one was restored from")
    private Integer restoreFromVersionNo;

    @Schema(description = "Creator")
    private Long creator;

    @Schema(description = "Creation time")
    private Date createdAt;

    @Schema(description = "Version of the masking rules for the snapshot data")
    private Integer redactionVersion;
}
