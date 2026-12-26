package xiaozhi.modules.knowledge.service;

import java.util.List;

/**
 * Orchestration service of the knowledge base module
 * Handles the complex processes that span KnowledgeBase and KnowledgeFiles, which removes the circular dependency
 * between the services.
 */
public interface KnowledgeManagerService {

    /**
     * Delete a knowledge base with all its documents (in the local DB and in RAGFlow)
     * 
     * @param datasetId Knowledge base ID
     */
    void deleteDatasetWithFiles(String datasetId);

    /**
     * Delete several knowledge bases with all their documents
     * 
     * @param datasetIds List of knowledge base IDs
     */
    void batchDeleteDatasetsWithFiles(List<String> datasetIds);
}
