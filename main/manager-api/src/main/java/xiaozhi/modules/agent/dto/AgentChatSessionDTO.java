package xiaozhi.modules.agent.dto;

import java.time.LocalDateTime;

import lombok.Data;

/**
 * Agent session list DTO
 */
@Data
public class AgentChatSessionDTO {
    /**
     * Session ID
     */
    private String sessionId;

    /**
     * Session time (timestamp in milliseconds, shown by the frontend in the local time zone)
     */
    private Long createdAtTimestamp;

    /**
     * Session time (wall-clock time in the database, without a time zone)
     *
     * @deprecated Only for older clients that have not been upgraded. New code always reads {@link
     *             #createdAtTimestamp}.
     *             Delete this field when the old web console and app are no longer used.
     */
    @Deprecated
    private LocalDateTime createdAt;

    /**
     * Number of chat messages
     */
    private Integer chatCount;

    /**
     * Session title
     */
    private String title;
}
