package xiaozhi.modules.voiceclone.dto;

import java.util.Date;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

/**
 * Voice clone response DTO
 * Shows voice clones in the frontend, with the model name and username
 */
@Data
@Schema(description = "Voice clone response DTO")
public class VoiceCloneResponseDTO {

    @Schema(description = "Unique ID")
    private String id;

    @Schema(description = "Voice name")
    private String name;

    @Schema(description = "Model ID")
    private String modelId;

    @Schema(description = "Model name")
    private String modelName;

    @Schema(description = "Voice ID")
    private String voiceId;

    @Schema(description = "Language")
    private String languages;

    @Schema(description = "User ID (refers to the user table)")
    private Long userId;

    @Schema(description = "Username")
    private String userName;

    @Schema(description = "Training status. 0: not trained, 1: training, 2: trained, 3: failed")
    private Integer trainStatus;

    @Schema(description = "Reason for the training error")
    private String trainError;

    @Schema(description = "Creation time")
    private Date createDate;

    @Schema(description = "Whether there is audio data")
    private Boolean hasVoice;
}