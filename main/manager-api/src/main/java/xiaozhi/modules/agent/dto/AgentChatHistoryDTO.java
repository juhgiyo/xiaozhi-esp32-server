package xiaozhi.modules.agent.dto;

import java.util.Date;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

/**
 * Agent chat history DTO
 */
@Data
@Schema(description = "Agent chat history")
public class AgentChatHistoryDTO {
    @Schema(description = "Creation time (timestamp in milliseconds, shown by the frontend in the local time zone)")
    private Long createdAtTimestamp;

    @Schema(description = "Creation time (kept for older clients)")
    @Deprecated
    private Date createdAt;

    @Schema(description = "Message type: 1 for the user, 2 for the agent")
    private Byte chatType;

    @Schema(description = "Chat content")
    private String content;

    @Schema(description = "Audio ID")
    private String audioId;

    @Schema(description = "MAC address")
    private String macAddress;
}
