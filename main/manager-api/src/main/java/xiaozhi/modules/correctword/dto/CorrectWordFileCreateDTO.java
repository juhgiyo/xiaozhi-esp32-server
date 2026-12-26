package xiaozhi.modules.correctword.dto;

import java.util.List;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import lombok.Data;

@Data
@Schema(description = "DTO for creating a replacement word file")
public class CorrectWordFileCreateDTO {

    @NotBlank(message = "The file name cannot be empty")
    @Schema(description = "File name")
    private String fileName;

    @NotEmpty(message = "The replacement words cannot be empty")
    @Schema(description = "Replacement words, one item each in the format: original word|replacement word")
    private List<String> content;

    @Schema(description = "File size in bytes, at most 1 MB")
    private Long fileSize;
}
