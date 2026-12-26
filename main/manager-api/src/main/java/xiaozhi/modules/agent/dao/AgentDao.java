package xiaozhi.modules.agent.dao;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.ResultMap;

import org.apache.ibatis.annotations.Select;
import xiaozhi.common.dao.BaseDao;
import xiaozhi.modules.agent.entity.AgentEntity;
import xiaozhi.modules.agent.vo.AgentInfoVO;

@Mapper
public interface AgentDao extends BaseDao<AgentEntity> {
    /**
     * Get the number of devices of an agent
     * 
     * @param agentId Agent ID
     * @return Number of devices
     */
    Integer getDeviceCountByAgentId(@Param("agentId") String agentId);

    /**
     * Find the default agent of a device by MAC address
     *
     * @param macAddress MAC address of the device
     * @return The default agent
     */
    @Select(" SELECT a.* FROM ai_device d " +
            " LEFT JOIN ai_agent a ON d.agent_id = a.id " +
            " WHERE d.mac_address = #{macAddress} " +
            " ORDER BY d.id DESC LIMIT 1")
    @ResultMap("xiaozhi.modules.agent.dao.AgentDao.AgentEntityMap")
    AgentEntity getDefaultAgentByMacAddress(@Param("macAddress") String macAddress);

    /**
     * Find an agent by ID, including its plugins
     *
     * @param agentId Agent ID
     */
    AgentInfoVO selectAgentInfoById(@Param("agentId") String agentId);

    /**
     * Lock the main record of the agent, so that writes to the same agent run one at a time
     *
     * @param agentId Agent ID
     */
    AgentEntity selectByIdForUpdate(@Param("agentId") String agentId);

    /**
     * Write exactly the agent fields covered by the snapshot, including null values in the snapshot.
     * Fields outside the snapshot, such as the owner and creation information, are not updated.
     *
     * @param agent Agent with the target snapshot applied
     * @return Number of affected rows
     */
    int updateSnapshotFields(@Param("agent") AgentEntity agent);
}
