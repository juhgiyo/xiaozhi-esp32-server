package xiaozhi.modules.agent.service.biz;

import xiaozhi.modules.agent.dto.AgentChatHistoryReportDTO;

/**
 * Business logic of the agent chat history
 *
 * @author Goody
 * @version 1.0, 2025/4/30
 * @since 1.0.0
 */
public interface AgentChatHistoryBizService {

    /**
     * Chat report
     *
     * @param agentChatHistoryReportDTO Input with the information needed for the chat report
     *                                  For example, the device MAC address, file type, and content
     * @return Upload result: true for success, false for failure
     */
    Boolean report(AgentChatHistoryReportDTO agentChatHistoryReportDTO);
}
