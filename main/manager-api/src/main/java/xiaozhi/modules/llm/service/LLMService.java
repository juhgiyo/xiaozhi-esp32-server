package xiaozhi.modules.llm.service;

import java.util.Set;

/**
 * LLM service interface
 * Supports several LLMs
 */
public interface LLMService {

    /** Returned instead of a summary if the service is not available */
    String SUMMARY_SERVICE_UNAVAILABLE = "The LLM service is not available, so no summary can be generated";
    /** Returned instead of a summary if no usable LLM configuration is found */
    String SUMMARY_MODEL_NOT_FOUND = "No usable LLM configuration found";
    /** Returned instead of a summary if the LLM configuration is incomplete */
    String SUMMARY_CONFIG_INCOMPLETE = "The LLM configuration is incomplete, so no summary can be generated";
    /** Returned instead of a summary if the LLM call fails */
    String SUMMARY_FAILED = "Failed to generate the summary. Try again later";
    /** All messages above. Callers must not treat them as a summary */
    Set<String> SUMMARY_FAILURES = Set.of(SUMMARY_SERVICE_UNAVAILABLE, SUMMARY_MODEL_NOT_FOUND,
            SUMMARY_CONFIG_INCOMPLETE, SUMMARY_FAILED);

    /**
     * Generate a chat summary
     * 
     * @param conversation   Conversation
     * @param promptTemplate Prompt template
     * @return Summary
     */
    String generateSummary(String conversation, String promptTemplate);

    /**
     * Generate a chat summary (with the default prompt)
     * 
     * @param conversation Conversation
     * @return Summary
     */
    String generateSummary(String conversation);

    /**
     * Generate a chat summary (with the given model ID)
     * 
     * @param conversation Conversation
     * @param modelId      Model ID
     * @return Summary
     */
    String generateSummaryWithModel(String conversation, String modelId);

    /**
     * Generate a chat summary (with the given model ID and prompt template)
     * 
     * @param conversation   Conversation
     * @param promptTemplate Prompt template
     * @param modelId        Model ID
     * @return Summary
     */
    String generateSummary(String conversation, String promptTemplate, String modelId);

    /**
     * Generate a chat summary (merged with the past memory)
     * 
     * @param conversation   Conversation
     * @param historyMemory  Past memory
     * @param promptTemplate Prompt template
     * @param modelId        Model ID
     * @return Summary
     */
    String generateSummaryWithHistory(String conversation, String historyMemory, String promptTemplate, String modelId);

    /**
     * Check whether the service is available
     * 
     * @return Whether it is available
     */
    boolean isAvailable();

    /**
     * Check whether the service of the given model is available
     * 
     * @param modelId Model ID
     * @return Whether it is available
     */
    boolean isAvailable(String modelId);

    /**
     * Generate a chat title
     * 
     * @param conversation Conversation
     * @param modelId      Model ID
     * @return Title (about 15 characters)
     */
    String generateTitle(String conversation, String modelId);
}