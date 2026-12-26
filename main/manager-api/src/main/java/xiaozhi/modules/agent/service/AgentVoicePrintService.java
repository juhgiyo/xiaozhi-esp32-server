package xiaozhi.modules.agent.service;

import java.util.List;

import xiaozhi.modules.agent.dto.AgentVoicePrintSaveDTO;
import xiaozhi.modules.agent.dto.AgentVoicePrintUpdateDTO;
import xiaozhi.modules.agent.vo.AgentVoicePrintVO;

/**
 * Agent voiceprint service
 *
 * @author zjy
 */
public interface AgentVoicePrintService {
    /**
     * Add a voiceprint to an agent
     *
     * @param dto Data of the voiceprint to save
     * @return true for success, false for failure
     */
    boolean insert(AgentVoicePrintSaveDTO dto);

    /**
     * Delete the given voiceprint of an agent
     *
     * @param userId       ID of the logged-in user
     * @param voicePrintId Voiceprint ID
     * @return true for success, false for failure
     */
    boolean delete(Long userId, String voicePrintId);

    /**
     * Get all voiceprints of the given agent
     *
     * @param userId  ID of the logged-in user
     * @param agentId Agent ID
     * @return List of voiceprints
     */
    List<AgentVoicePrintVO> list(Long userId, String agentId);

    /**
     * Update the given voiceprint of an agent
     *
     * @param userId ID of the logged-in user
     * @param dto    New data of the voiceprint
     * @return true for success, false for failure
     */
    boolean update(Long userId, AgentVoicePrintUpdateDTO dto);

}
