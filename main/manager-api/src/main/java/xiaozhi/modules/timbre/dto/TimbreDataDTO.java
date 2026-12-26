package xiaozhi.modules.timbre.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import lombok.Data;

/**
 * DTO of the voice table
 * 
 * @author zjy
 * @since 2025-3-21
 */
@Data
@Schema(description = "Voice table information")
public class TimbreDataDTO {

    @Schema(description = "Language")
    @NotBlank(message = "{timbre.languages.require}")
    private String languages;

    @Schema(description = "Voice name")
    @NotBlank(message = "{timbre.name.require}")
    private String name;

    @Schema(description = "Notes")
    private String remark;

    @Schema(description = "Path of the reference audio")
    private String referenceAudio;

    @Schema(description = "Reference text")
    private String referenceText;

    @Schema(description = "Sort order")
    @Min(value = 0, message = "{sort.number}")
    private Long sort;

    @Schema(description = "Primary key of the TTS model")
    @NotBlank(message = "{timbre.ttsModelId.require}")
    private String ttsModelId;

    @Schema(description = "Voice code")
    @NotBlank(message = "{timbre.ttsVoice.require}")
    private String ttsVoice;

    @Schema(description = "Address of the audio")
    private String voiceDemo;
}
