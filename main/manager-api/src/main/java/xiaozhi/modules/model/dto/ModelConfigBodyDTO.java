package xiaozhi.modules.model.dto;

import java.io.Serial;

import cn.hutool.json.JSONObject;
import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

@Data
@Schema(description = "Model provider")
public class ModelConfigBodyDTO {

    @Serial
    private static final long serialVersionUID = 1L;

    @Schema(description = "Model ID. Generated automatically if left empty")
    private String id;

    @Schema(description = "Model code (such as AliLLM or DoubaoTTS)")
    private String modelCode;

    @Schema(description = "Model name")
    private String modelName;

    @Schema(description = "Whether this is the default configuration (0: no, 1: yes)")
    private Integer isDefault;

    @Schema(description = "Whether it is enabled")
    private Integer isEnabled;

    @Schema(description = "Model configuration (JSON)")
    private JSONObject configJson;

    @Schema(description = "Link to the official documentation")
    private String docLink;

    @Schema(description = "Notes")
    private String remark;

    @Schema(description = "Sort order")
    private Integer sort;
}
