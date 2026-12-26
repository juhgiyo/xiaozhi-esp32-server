package xiaozhi.modules.agent.service;

/**
 * Agent chat summary service
 */
public interface AgentChatSummaryService {

    /**
     * Generate a chat summary by session ID and save it to the agent memory
     * 
     * @param sessionId Session ID
     * @return Whether it was saved
     */
    boolean generateAndSaveChatSummary(String sessionId);

    /**
     * Generate and save a chat title by session ID
     *
     * @param sessionId Session ID
     * @return Whether it succeeded
     */
    boolean generateAndSaveChatTitle(String sessionId);
}