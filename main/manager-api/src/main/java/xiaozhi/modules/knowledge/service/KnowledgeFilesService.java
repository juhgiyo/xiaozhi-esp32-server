package xiaozhi.modules.knowledge.service;

import java.util.List;
import java.util.Map;

import org.springframework.web.multipart.MultipartFile;

import xiaozhi.common.page.PageData;
import xiaozhi.modules.knowledge.dto.KnowledgeFilesDTO;
import xiaozhi.modules.knowledge.dto.document.ChunkDTO;
import xiaozhi.modules.knowledge.dto.document.RetrievalDTO;
import xiaozhi.modules.knowledge.dto.document.DocumentDTO;

/**
 * Knowledge base document service interface
 */
public interface KnowledgeFilesService {

        /**
         * Get a page of documents
         * 
         * @param knowledgeFilesDTO Query condition
         * @param page              Page number
         * @param limit             Number of records per page
         * @return Paged data
         */
        PageData<KnowledgeFilesDTO> getPageList(KnowledgeFilesDTO knowledgeFilesDTO, Integer page, Integer limit);

        /**
         * Get the details of a document by document ID and knowledge base ID
         * 
         * @param documentId Document ID
         * @param datasetId  Knowledge base ID
         * @return Document details (typed InfoVO)
         */
        DocumentDTO.InfoVO getByDocumentId(String documentId, String datasetId);

        /**
         * Upload a document to the knowledge base
         * 
         * @param datasetId    Knowledge base ID
         * @param file         The uploaded file
         * @param name         Document name
         * @param metaFields   Metadata fields
         * @param chunkMethod  Chunking method
         * @param parserConfig Parser configuration
         * @return Information about the uploaded document
         */
        KnowledgeFilesDTO uploadDocument(String datasetId, MultipartFile file, String name,
                        Map<String, Object> metaFields, String chunkMethod,
                        Map<String, Object> parserConfig);

        /**
         * Delete several documents
         * 
         * @param datasetId Knowledge base ID
         * @param req       Parameters of the deletion (with the list of document IDs)
         */
        void deleteDocuments(String datasetId, DocumentDTO.BatchIdReq req);

        /**
         * Get the RAG configuration
         * 
         * @param ragModelId RAG model configuration ID
         * @return RAG configuration
         */
        Map<String, Object> getRAGConfig(String ragModelId);

        /**
         * Parse documents (split them into chunks)
         * 
         * @param datasetId   Knowledge base ID
         * @param documentIds List of document IDs
         * @return Parsing result
         */
        boolean parseDocuments(String datasetId, List<String> documentIds);

        /**
         * List the chunks of the given document
         * 
         * @param datasetId  Knowledge base ID
         * @param documentId Document ID
         * @param req        Parameters of the chunk list
         * @return Chunk list
         */
        ChunkDTO.ListVO listChunks(String datasetId, String documentId, ChunkDTO.ListReq req);

        /**
         * Retrieval test
         * 
         * @param req Parameters of the retrieval test
         * @return Result of the retrieval test
         */
        RetrievalDTO.ResultVO retrievalTest(RetrievalDTO.TestReq req);

        /**
         * Save the shadow record of a document
         */
        boolean saveDocumentShadow(String datasetId, KnowledgeFilesDTO result, String originalName, String chunkMethod,
                        Map<String, Object> parserConfig);

        /**
         * Delete the shadow records of several documents and sync the statistics
         * 
         * @param documentIds List of document IDs
         * @param datasetId   Dataset ID
         * @param chunkDelta  Total number of chunks to subtract
         * @param tokenDelta  Total number of tokens to subtract
         */
        void deleteDocumentShadows(List<String> documentIds, String datasetId, Long chunkDelta, Long tokenDelta);

        /**
         * Delete all documents of a dataset by its ID (only for cascading deletes)
         * 
         * @param datasetId Dataset ID
         */
        void deleteDocumentsByDatasetId(String datasetId);

        /**
         * Sync all documents with the status RUNNING (called by the scheduled task)
         */
        void syncRunningDocuments();

        /**
         * Sync all documents from RAGFlow to the local shadow table
         * Gets all remote documents, compares them with the local shadow table, and inserts the missing records
         *
         * @param datasetId Dataset ID
         * @return Number of newly synced documents
         */
        int syncDocumentsFromRAG(String datasetId);
}