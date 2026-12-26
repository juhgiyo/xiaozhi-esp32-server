package xiaozhi.modules.agent.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

import lombok.Data;

/**
 * Object returned by the voiceprint recognition API
 */
@Data
public class IdentifyVoicePrintResponse {
    /**
     * ID of the best matching voiceprint
     */
    @JsonProperty("speaker_id")
    private String speakerId;
    /**
     * Score of the voiceprint
     */
    private Double score;
}
