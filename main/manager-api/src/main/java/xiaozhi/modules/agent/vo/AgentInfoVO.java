package xiaozhi.modules.agent.vo;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;
import lombok.EqualsAndHashCode;
import xiaozhi.modules.agent.dto.ContextProviderDTO;
import xiaozhi.modules.agent.entity.AgentEntity;
import xiaozhi.modules.agent.entity.AgentPluginMapping;

import java.util.List;

/**
 * VO returned with the agent information
 * It extends the AgentEntity class directly. To control the returned fields later, copy the fields out
 */
@EqualsAndHashCode(callSuper = true)
@Data
public class AgentInfoVO extends AgentEntity
{
    @Schema(description = "List of plugin IDs")
    private List<AgentPluginMapping> functions;

    @Schema(description = "Context source settings")
    private List<ContextProviderDTO> contextProviders;

    @Schema(description = "List of replacement word file IDs")
    private List<String> correctWordFileIds;

    @Schema(description = "Version number of the current configuration")
    private Integer currentVersionNo;
}
