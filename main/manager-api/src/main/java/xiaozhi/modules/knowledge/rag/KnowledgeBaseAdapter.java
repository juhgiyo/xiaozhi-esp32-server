package xiaozhi.modules.knowledge.rag;

import java.util.List;
import java.util.Map;

import xiaozhi.modules.knowledge.dto.dataset.DatasetDTO;

import xiaozhi.common.page.PageData;
import xiaozhi.modules.knowledge.dto.KnowledgeFilesDTO;
import xiaozhi.modules.knowledge.dto.document.DocumentDTO;
import xiaozhi.modules.knowledge.dto.document.ChunkDTO;
import xiaozhi.modules.knowledge.dto.document.RetrievalDTO;
import java.util.function.Consumer;

/**
 * Abstract base class of the knowledge base API adapters
 * Defines the common knowledge base operations, so that different backend APIs can implement them
 */
public abstract class KnowledgeBaseAdapter {

        /**
         * Get the type of the adapter
         * 
         * @return Adapter type (such as ragflow, milvus, or pinecone)
         */
        public abstract String getAdapterType();

        /**
         * Initialize the adapter configuration
         * 
         * @param config Configuration parameters
         */
        public abstract void initialize(Map<String, Object> config);

        /**
         * Check whether the configuration is valid
         * 
         * @param config Configuration parameters
         * @return Result of the check
         */
        public abstract boolean validateConfig(Map<String, Object> config);

        /**
         * Get a page of documents
         * 
         * @param datasetId   Knowledge base ID
         * @param queryParams Query parameters
         * @param page        Page number
         * @param limit       Number of records per page
         * @return Paged data
         */
        public abstract PageData<KnowledgeFilesDTO> getDocumentList(String datasetId,
                        DocumentDTO.ListReq req);

        /**
         * Get the details of a document by ID
         * 
         * @param datasetId  Knowledge base ID
         * @param documentId Document ID
         * @return Document details (typed InfoVO)
         */
        public abstract DocumentDTO.InfoVO getDocumentById(String datasetId, String documentId);

        /**
         * Upload a document to the knowledge base
         * 
         * @param req Parameters of the upload
         * @return Information about the uploaded document
         */
        public abstract KnowledgeFilesDTO uploadDocument(DocumentDTO.UploadReq req);

        /**
         * Get a page of documents by status
         * 
         * @param datasetId Knowledge base ID
         * @param status    Parsing status of the document
         * @param page      Page number
         * @param limit     Number of records per page
         * @return Paged data
         */
        public abstract PageData<KnowledgeFilesDTO> getDocumentListByStatus(String datasetId,
                        Integer status,
                        Integer page,
                        Integer limit);

        /**
         * Delete documents (one or several)
         * 
         * @param datasetId Knowledge base ID
         * @param req       Request object with the list of document IDs
         */
        public abstract void deleteDocument(String datasetId, DocumentDTO.BatchIdReq req);

        /**
         * Parse documents (split them into chunks)
         * 
         * @param datasetId   Knowledge base ID
         * @param documentIds List of document IDs
         * @return Parsing result
         */
        public abstract boolean parseDocuments(String datasetId, List<String> documentIds);

        /**
         * List the chunks of the given document
         * 
         * @param datasetId  Knowledge base ID
         * @param documentId Document ID
         * @param req        Parameters of the list (such as pages and keywords)
         * @return Chunk list VO
         */
        public abstract ChunkDTO.ListVO listChunks(String datasetId,
                        String documentId,
                        ChunkDTO.ListReq req);

        /**
         * Retrieval test: find the related chunks in the knowledge base
         * 
         * @param req Parameters of the retrieval test
         * @return Result of the retrieval test
         */
        public abstract RetrievalDTO.ResultVO retrievalTest(
                        RetrievalDTO.TestReq req);

        /**
         * Test the connection
         * 
         * @return Result of the connection test
         */
        public abstract boolean testConnection();

        /**
         * Get the status of the adapter
         * 
         * @return Status information
         */
        public abstract Map<String, Object> getStatus();

        /**
         * Get the supported configuration parameters
         * 
         * @return Description of the configuration parameters
         */
        public abstract Map<String, Object> getSupportedConfig();

        /**
         * Get the default configuration
         * 
         * @return Default configuration
         */
        public abstract Map<String, Object> getDefaultConfig();

        /**
         * Create a dataset
         * 
         * @param req Parameters for creating the file
         * @return Dataset details
         */
        public abstract DatasetDTO.InfoVO createDataset(DatasetDTO.CreateReq req);

        /**
         * Update a dataset
         * 
         * @param datasetId Dataset ID
         * @param req       Parameters of the update
         * @return Dataset details
         */
        public abstract DatasetDTO.InfoVO updateDataset(String datasetId, DatasetDTO.UpdateReq req);

        /**
         * Delete datasets
         * 
         * @param req Parameters of the deletion (with the list of IDs)
         * @return Result of the batch operation
         */
        public abstract DatasetDTO.BatchOperationVO deleteDataset(DatasetDTO.BatchIdReq req);

        /**
         * Get the number of documents of a dataset
         *
         * @param datasetId Dataset ID
         * @return Number of documents
         */
        public abstract Integer getDocumentCount(String datasetId);

        /**
         * Get all information about a dataset (such as its name, description, and number of documents)
         * Used to detect whether it was deleted in RAGFlow and to sync changes of the name and description
         *
         * @param datasetId Dataset ID
         * @return Dataset details, or null if it does not exist in RAGFlow
         */
        public abstract DatasetDTO.InfoVO getDatasetInfo(String datasetId);

        /**
         * Send a streaming request (SSE)
         * 
         * @param endpoint API endpoint
         * @param body     Request body
         * @param onData   Data callback
         */
        public abstract void postStream(String endpoint, Object body, Consumer<String> onData);

        /**
         * Ask a SearchBot
         *
         * @param config RAG configuration
         * @param body   Request body
         * @param onData Data callback
         * @return Response object
         */
        public abstract Object postSearchBotAsk(Map<String, Object> config, Object body,
                        Consumer<String> onData);

        /**
         * Chat with an AgentBot
         *
         * @param config  RAG configuration
         * @param agentId Agent ID
         * @param body    Request body
         * @param onData  Data callback
         */
        public abstract void postAgentBotCompletion(Map<String, Object> config, String agentId, Object body,
                        Consumer<String> onData);
}