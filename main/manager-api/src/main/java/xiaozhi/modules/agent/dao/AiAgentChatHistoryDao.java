package xiaozhi.modules.agent.dao;

import java.util.List;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.baomidou.mybatisplus.core.metadata.IPage;

import xiaozhi.modules.agent.dto.AgentChatSessionDTO;
import xiaozhi.modules.agent.entity.AgentChatHistoryEntity;

/**
 * {@link AgentChatHistoryEntity} DAO of the agent chat history
 *
 * @author Goody
 * @version 1.0, 2025/4/30
 * @since 1.0.0
 */
@Mapper
public interface AiAgentChatHistoryDao extends BaseMapper<AgentChatHistoryEntity> {

    /**
     * Get a page of the sessions of an agent (grouped by session_id)
     */
    IPage<AgentChatSessionDTO> selectSessionPage(@Param("page") IPage<AgentChatSessionDTO> page,
            @Param("agentId") String agentId);

    /**
     * Delete the chat history by agent ID
     *
     * @param agentId Agent ID
     */
    void deleteHistoryByAgentId(String agentId);

    /**
     * Delete the audio IDs by agent ID
     *
     * @param agentId Agent ID
     */
    void deleteAudioIdByAgentId(String agentId);

    /**
     * Get all audio IDs by agent ID
     *
     * @param agentId Agent ID
     * @return List of audio IDs
     */
    List<String> getAudioIdsByAgentId(String agentId);

    /**
     * Delete several audio clips
     *
     * @param audioIds List of audio IDs
     */
    void deleteAudioByIds(@Param("audioIds") List<String> audioIds);
}
