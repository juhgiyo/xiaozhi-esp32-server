package xiaozhi.modules.agent.service;

import xiaozhi.common.service.BaseService;
import xiaozhi.modules.agent.entity.AgentContextProviderEntity;

public interface AgentContextProviderService extends BaseService<AgentContextProviderEntity> {
    /**
     * Get the context source settings by agent ID
     * @param agentId Agent ID
     * @return Context source settings entity
     */
    AgentContextProviderEntity getByAgentId(String agentId);

    /**
     * Save or update the context source settings
     * @param entity Entity
     */
    void saveOrUpdateByAgentId(AgentContextProviderEntity entity);

    /**
     * Delete the context source settings by agent ID
     * @param agentId Agent ID
     */
    void deleteByAgentId(String agentId);
}
