package xiaozhi.modules.knowledge.service;

import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.knowledge.dto.KnowledgeBaseDTO;
import xiaozhi.modules.knowledge.entity.KnowledgeBaseEntity;
import xiaozhi.modules.model.dto.ModelBasicInfoDTO;

/**
 * Knowledge base service interface
 */
public interface KnowledgeBaseService extends BaseService<KnowledgeBaseEntity> {

    /**
     * Get a page of knowledge bases
     * 
     * @param knowledgeBaseDTO Query condition
     * @param page             Page number
     * @param limit            Number of records per page
     * @return Paged data
     */
    PageData<KnowledgeBaseDTO> getPageList(KnowledgeBaseDTO knowledgeBaseDTO, Integer page, Integer limit);

    /**
     * Get the details of a knowledge base by ID
     * 
     * @param id Knowledge base ID
     * @return Knowledge base details
     */
    KnowledgeBaseDTO getById(String id);

    /**
     * Add a knowledge base
     * 
     * @param knowledgeBaseDTO Knowledge base information
     * @return The new knowledge base
     */
    KnowledgeBaseDTO save(KnowledgeBaseDTO knowledgeBaseDTO);

    /**
     * Update a knowledge base
     * 
     * @param knowledgeBaseDTO Knowledge base information
     * @return The updated knowledge base
     */
    KnowledgeBaseDTO update(KnowledgeBaseDTO knowledgeBaseDTO);

    /**
     * Find a knowledge base by its knowledge base ID
     * 
     * @param datasetId Knowledge base ID
     * @return Knowledge base details
     */
    KnowledgeBaseDTO getByDatasetId(String datasetId);

    /**
     * Find knowledge bases by their knowledge base IDs
     *
     * @param datasetIdList Collection of knowledge base IDs
     * @return Knowledge base details
     */
    List<KnowledgeBaseDTO> getByDatasetIdList(List<String> datasetIdList);

    /**
     * Delete a knowledge base by its knowledge base ID
     * 
     * @param datasetId Knowledge base ID
     */
    void deleteByDatasetId(String datasetId);

    /**
     * Get the RAG configuration
     * 
     * @param ragModelId RAG model configuration ID
     * @return RAG configuration
     */
    Map<String, Object> getRAGConfig(String ragModelId);

    /**
     * Get the RAG configuration of a knowledge base by its ID
     * 
     * @param datasetId Knowledge base ID
     * @return RAG configuration
     */
    Map<String, Object> getRAGConfigByDatasetId(String datasetId);

    /**
     * Get the RAG models
     * 
     * @return List of RAG models
     */
    List<ModelBasicInfoDTO> getRAGModels();

    /**
     * Update the statistics of a knowledge base (called back by the file service)
     * 
     * @param datasetId  Knowledge base ID
     * @param docDelta   Change in the number of documents
     * @param chunkDelta Change in the number of chunks
     * @param tokenDelta Change in the number of tokens
     */
    void updateStatistics(String datasetId, Integer docDelta, Long chunkDelta, Long tokenDelta);
}
