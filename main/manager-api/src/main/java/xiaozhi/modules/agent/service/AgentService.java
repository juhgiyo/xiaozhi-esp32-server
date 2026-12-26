package xiaozhi.modules.agent.service;

import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.agent.dto.AgentCreateDTO;
import xiaozhi.modules.agent.dto.AgentDTO;
import xiaozhi.modules.agent.dto.AgentMemoryDTO;
import xiaozhi.modules.agent.dto.AgentUpdateDTO;
import xiaozhi.modules.agent.entity.AgentEntity;
import xiaozhi.modules.agent.vo.AgentInfoVO;

/**
 * Service for the agent table
 *
 * @author Goody
 * @version 1.0, 2025/4/30
 * @since 1.0.0
 */
public interface AgentService extends BaseService<AgentEntity> {
    /**
     * Get the agents for the administrator
     *
     * @param params Query parameters
     * @return Paged data
     */
    PageData<AgentEntity> adminAgentList(Map<String, Object> params);

    /**
     * Get an agent by ID
     *
     * @param id Agent ID
     * @return Agent entity
     */
    AgentInfoVO getAgentById(String id);

    /**
     * Get an agent by ID that the current user can access
     *
     * @param id     Agent ID
     * @param userId ID of the current user
     * @return Agent entity
     */
    AgentInfoVO getAgentById(String id, Long userId);

    /**
     * Insert an agent
     *
     * @param entity Agent entity
     * @return Whether it succeeded
     */
    boolean insert(AgentEntity entity);

    /**
     * Delete agents by user ID
     *
     * @param userId User ID
     */
    void deleteAgentByUserId(Long userId);

    /**
     * Delete an agent and its related data
     *
     * @param agentId Agent ID
     */
    void deleteAgent(String agentId);

    /**
     * Get the agents of the user
     *
     * @param userId User ID
     * @param keyword Search keyword
     * @param searchType Search type (name: search by name, mac: search by MAC address)
     * @return List of agents
     */
    List<AgentDTO> getUserAgents(Long userId, String keyword, String searchType);

    /**
     * Get the number of devices by agent ID
     *
     * @param agentId Agent ID
     * @return Number of devices
     */
    Integer getDeviceCountByAgentId(String agentId);

    /**
     * Find the default agent of a device by MAC address
     *
     * @param macAddress MAC address of the device
     * @return The default agent, or null if there is none
     */
    AgentEntity getDefaultAgentByMacAddress(String macAddress);

    /**
     * Check whether the user can access the agent
     *
     * @param agentId Agent ID
     * @param userId  User ID
     * @return Whether the user has permission
     */
    boolean checkAgentPermission(String agentId, Long userId);

    /**
     * Update an agent
     *
     * @param agentId Agent ID
     * @param dto     Information needed to update the agent
     */
    void updateAgentById(String agentId, AgentUpdateDTO dto);

    /**
     * Update an agent that the current user can access
     *
     * @param agentId Agent ID
     * @param dto     Information needed to update the agent
     * @param userId  ID of the current user
     */
    void updateAgentById(String agentId, AgentUpdateDTO dto, Long userId);

    /**
     * Update the memory of an agent that the current user can access, by device MAC address
     *
     * @param macAddress MAC address of the device
     * @param dto        Agent memory
     * @param userId     ID of the current user
     */
    void updateAgentMemoryByDeviceMacAddress(String macAddress, AgentMemoryDTO dto, Long userId);

    /**
     * Delete an agent that the current user can access
     *
     * @param agentId Agent ID
     * @param userId  ID of the current user
     */
    void deleteAgentById(String agentId, Long userId);

    /**
     * Update an agent
     *
     * @param agentId        Agent ID
     * @param dto            Information needed to update the agent
     * @param createSnapshot Whether to create a configuration snapshot
     */
    void updateAgentById(String agentId, AgentUpdateDTO dto, boolean createSnapshot);

    /**
     * Create an agent
     *
     * @param dto Information needed to create the agent
     * @return ID of the created agent
     */
    String createAgent(AgentCreateDTO dto);


}
