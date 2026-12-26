package xiaozhi.modules.agent.service;

import java.util.List;
import java.util.Map;

import com.baomidou.mybatisplus.extension.repository.IRepository;

import xiaozhi.common.page.PageData;
import xiaozhi.modules.agent.dto.AgentChatHistoryDTO;
import xiaozhi.modules.agent.dto.AgentChatSessionDTO;
import xiaozhi.modules.agent.entity.AgentChatHistoryEntity;
import xiaozhi.modules.agent.vo.AgentChatHistoryUserVO;

/**
 * Service for the agent chat history table
 *
 * @author Goody
 * @version 1.0, 2025/4/30
 * @since 1.0.0
 */
public interface AgentChatHistoryService extends IRepository<AgentChatHistoryEntity> {

    /**
     * Get the sessions of an agent by agent ID
     *
     * @param params Query parameters, with agentId, page, and limit
     * @return Page of sessions
     */
    PageData<AgentChatSessionDTO> getSessionListByAgentId(Map<String, Object> params);

    /**
     * Get the chat history by session ID
     *
     * @param agentId   Agent ID
     * @param sessionId Session ID
     * @return List of chat history records
     */
    List<AgentChatHistoryDTO> getChatHistoryBySessionId(String agentId, String sessionId);

    /**
     * Get the agent ID by session ID
     *
     * @param sessionId Session ID
     * @return Agent ID
     */
    String getAgentIdBySessionId(String sessionId);

    /**
     * Delete the chat history by agent ID
     *
     * @param agentId     Agent ID
     * @param deleteAudio Whether to delete the audio
     * @param deleteText  Whether to delete the text
     */
    void deleteByAgentId(String agentId, Boolean deleteAudio, Boolean deleteText);

    /**
     * Get the last 50 user messages of an agent (with audio data)
     *
     * @param agentId Agent ID
     * @return List of chat history records (user messages only)
     */
    List<AgentChatHistoryUserVO> getRecentlyFiftyByAgentId(String agentId);

    /**
     * Get the chat content by audio data ID
     *
     * @param audioId Audio ID
     * @return Chat content
     */
    String getContentByAudioId(String audioId);

    /**
     * Get the agent ID by audio ID
     *
     * @param audioId Audio ID
     * @return Agent ID
     */
    String getAgentIdByAudioId(String audioId);


    /**
     * Check whether the audio ID belongs to the agent
     *
     * @param audioId Audio ID
     * @param agentId Audio ID
     * @return true if it belongs to the agent, false if not
     */
    boolean isAudioOwnedByAgent(String audioId,String agentId);
}
