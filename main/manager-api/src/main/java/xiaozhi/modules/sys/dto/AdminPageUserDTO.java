package xiaozhi.modules.sys.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Min;
import lombok.Data;

/**
 * DTO with the parameters of the paged user query of the administrator
 * 
 * @author zjy
 * @since 2025-3-21
 */
@Data
@Schema(description = "DTO with the parameters of the paged user query of the administrator")
public class AdminPageUserDTO {

    @Schema(description = "Phone number")
    private String mobile;

    @Schema(description = "Page number")
    @Min(value = 0, message = "{sort.number}")
    private String page;

    @Schema(description = "Number of records shown")
    @Min(value = 0, message = "{sort.number}")
    private String limit;
}
