package xiaozhi.modules.agent.vo;

import lombok.Data;

import java.util.Date;

/**
 * VO for listing the voiceprints of an agent
 */
@Data
public class AgentVoicePrintVO {

    /**
     * Primary key ID
     */
    private String id;
    /**
     * Audio file ID
     */
    private String audioId;
    /**
     * Name of the person the voiceprint belongs to
     */
    private String sourceName;
    /**
     * Description of the person the voiceprint belongs to
     */
    private String introduce;
    /**
     * Creation time
     */
    private Date createDate;
}
