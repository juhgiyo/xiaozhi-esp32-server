package xiaozhi.modules.knowledge.service.impl;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Date;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

import org.apache.commons.lang3.StringUtils;
import org.springframework.beans.BeanUtils;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Lazy;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.UpdateWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;

import lombok.extern.slf4j.Slf4j;
import xiaozhi.common.exception.ErrorCode;
import org.springframework.util.CollectionUtils;
import xiaozhi.common.exception.RenException;
import xiaozhi.modules.knowledge.dto.KnowledgeBaseDTO;
import xiaozhi.modules.knowledge.dto.KnowledgeFilesDTO;
import xiaozhi.modules.knowledge.dto.document.ChunkDTO;
import xiaozhi.modules.knowledge.dto.document.RetrievalDTO;
import xiaozhi.modules.knowledge.dto.document.DocumentDTO;
import xiaozhi.common.page.PageData;
import xiaozhi.common.redis.RedisKeys;
import xiaozhi.common.redis.RedisUtils;
import xiaozhi.common.service.impl.BaseServiceImpl;
import xiaozhi.modules.knowledge.dao.DocumentDao;
import xiaozhi.modules.knowledge.entity.DocumentEntity;
import xiaozhi.modules.knowledge.rag.KnowledgeBaseAdapter;
import xiaozhi.modules.knowledge.rag.KnowledgeBaseAdapterFactory;
import xiaozhi.modules.knowledge.service.KnowledgeBaseService;
import xiaozhi.modules.knowledge.service.KnowledgeFilesService;
import xiaozhi.modules.security.user.SecurityUser;

@Service
@Slf4j
public class KnowledgeFilesServiceImpl extends BaseServiceImpl<DocumentDao, DocumentEntity>
        implements KnowledgeFilesService {

    private final KnowledgeBaseService knowledgeBaseService;
    private final DocumentDao documentDao;
    private final ObjectMapper objectMapper;
    private final RedisUtils redisUtils;

    public KnowledgeFilesServiceImpl(KnowledgeBaseService knowledgeBaseService,
            DocumentDao documentDao,
            ObjectMapper objectMapper,
            RedisUtils redisUtils) {
        this.knowledgeBaseService = knowledgeBaseService;
        this.documentDao = documentDao;
        this.objectMapper = objectMapper;
        this.redisUtils = redisUtils;
    }

    @Lazy
    @Autowired
    private KnowledgeFilesService self;

    @Override
    public Map<String, Object> getRAGConfig(String ragModelId) {
        return knowledgeBaseService.getRAGConfig(ragModelId);
    }

    @Override
    public PageData<KnowledgeFilesDTO> getPageList(KnowledgeFilesDTO knowledgeFilesDTO, Integer page, Integer limit) {
        log.info("=== Getting the knowledge base document list (Local-First version) ===");
        String datasetId = knowledgeFilesDTO.getDatasetId();
        if (StringUtils.isBlank(datasetId)) {
            throw new RenException(ErrorCode.RAG_DATASET_ID_AND_MODEL_ID_NOT_NULL);
        }

        // Full sync: get the remote documents from RAGFlow in real time, so that remote changes are seen
        // immediately
        try {
            self.syncDocumentsFromRAG(datasetId);
        } catch (Exception e) {
            log.warn("Failed to sync all documents from RAGFlow (local queries still work): datasetId={}, error={}", datasetId, e.getMessage());
        }

        // 1. Get the data of the local shadow table (MyBatis-Plus pagination)
        Page<DocumentEntity> pageParams = new Page<>(page, limit);
        QueryWrapper<DocumentEntity> queryWrapper = new QueryWrapper<>();
        queryWrapper.eq("dataset_id", datasetId);
        if (StringUtils.isNotBlank(knowledgeFilesDTO.getName())) {
            queryWrapper.like("name", knowledgeFilesDTO.getName());
        }
        if (StringUtils.isNotBlank(knowledgeFilesDTO.getRun())) {
            queryWrapper.eq("run", knowledgeFilesDTO.getRun());
        }
        if (StringUtils.isNotBlank(knowledgeFilesDTO.getStatus())) {
            queryWrapper.eq("status", knowledgeFilesDTO.getStatus());
        }
        queryWrapper.orderByDesc("created_at");

        // 2. Run the local query
        Page<DocumentEntity> iPage = documentDao.selectPage(pageParams, queryWrapper);

        // 3. Convert to DTOs by hand
        List<KnowledgeFilesDTO> dtoList = new ArrayList<>();
        for (DocumentEntity entity : iPage.getRecords()) {
            dtoList.add(convertEntityToDTO(entity));
        }
        PageData<KnowledgeFilesDTO> pageData = new PageData<>(dtoList, iPage.getTotal());

        // 4. Dynamic status sync (with rate limiting and protection)
        // [Bug Fix] P1: more statuses are synced. CANCEL/FAIL are also synced at a low rate, so that they can
        // recover
        if (pageData.getList() != null && !pageData.getList().isEmpty()) {
            KnowledgeBaseAdapter adapter = null;
            for (KnowledgeFilesDTO dto : pageData.getList()) {
                String runStatus = dto.getRun();
                // High priority sync: RUNNING/UNSTART (5-second cooldown)
                boolean isActiveSync = "RUNNING".equals(runStatus) || "UNSTART".equals(runStatus);
                // Low-rate recovery sync: CANCEL/FAIL (60-second cooldown), so that a wrong status does not stay
                // forever
                boolean isRecoverySync = "CANCEL".equals(runStatus) || "FAIL".equals(runStatus);
                boolean needSync = isActiveSync || isRecoverySync;

                if (needSync) {
                    // Rate limit: 5-second cooldown for active statuses, 60-second cooldown for recovery statuses
                    long cooldownMs = isActiveSync ? 5000 : 60000;
                    DocumentEntity localEntity = documentDao.selectOne(new QueryWrapper<DocumentEntity>()
                            .eq("document_id", dto.getDocumentId()));
                    if (localEntity != null && localEntity.getLastSyncAt() != null) {
                        long diff = System.currentTimeMillis() - localEntity.getLastSyncAt().getTime();
                        if (diff < cooldownMs) {
                            continue;
                        }
                    }

                    // Create the adapter only when a sync is really needed
                    if (adapter == null) {
                        try {
                            Map<String, Object> ragConfig = knowledgeBaseService.getRAGConfigByDatasetId(datasetId);
                            adapter = KnowledgeBaseAdapterFactory.getAdapter(extractAdapterType(ragConfig), ragConfig);
                        } catch (Exception e) {
                            log.warn("Sync stopped: could not initialize the adapter, {}", e.getMessage());
                            break;
                        }
                    }
                    // [Key Fix] Remember the number of tokens before the sync, to calculate the change
                    Long oldTokenCount = dto.getTokenCount() != null ? dto.getTokenCount() : 0L;

                    syncDocumentStatusWithRAG(dto, adapter);

                    // Calculate the change and update the knowledge base statistics (same as the scheduled task)
                    Long newTokenCount = dto.getTokenCount() != null ? dto.getTokenCount() : 0L;
                    Long tokenDelta = newTokenCount - oldTokenCount;
                    if (tokenDelta != 0) {
                        knowledgeBaseService.updateStatistics(datasetId, 0, 0L, tokenDelta);
                        log.info("Lazy sync: corrected the knowledge base statistics, docId={}, tokenDelta={}", dto.getDocumentId(), tokenDelta);
                    }
                }
            }
        }

        log.info("Got the document list, total: {}", pageData.getTotal());
        return pageData;
    }

    /**
     * Convert the local entity to a DTO and match the fields with different names by hand (size -> fileSize, type
     * -> fileType)
     */
    private KnowledgeFilesDTO convertEntityToDTO(DocumentEntity entity) {
        if (entity == null) {
            return null;
        }
        KnowledgeFilesDTO dto = new KnowledgeFilesDTO();
        // 1. Copy the basic fields
        BeanUtils.copyProperties(entity, dto);

        // Issue 2: correct the meaning of the ID. The frontend uses id as the primary key for its operations.
        // In this module, always map the remote documentId to the id of the DTO, so that the frontend uses the
        // same ID for details, deletion, and other operations.
        dto.setId(entity.getDocumentId());

        // 2. Convert the local entity to a DTO and match the fields with different names by hand (size ->
        // fileSize, type -> fileType)
        dto.setFileSize(entity.getSize());
        dto.setFileType(entity.getType());
        dto.setRun(entity.getRun());
        dto.setChunkCount(entity.getChunkCount());
        dto.setTokenCount(entity.getTokenCount());
        dto.setError(entity.getError());

        // 3. Deserialize the custom metadata JSON (Issue 3)
        if (StringUtils.isNotBlank(entity.getMetaFields())) {
            try {
                dto.setMetaFields(objectMapper.readValue(entity.getMetaFields(),
                        new TypeReference<Map<String, Object>>() {
                        }));
            } catch (Exception e) {
                log.warn("Failed to deserialize MetaFields, entityId: {}, error: {}", entity.getId(), e.getMessage());
            }
        }

        // 4. Deserialize the parser configuration JSON
        if (StringUtils.isNotBlank(entity.getParserConfig())) {
            try {
                dto.setParserConfig(objectMapper.readValue(entity.getParserConfig(),
                        new com.fasterxml.jackson.core.type.TypeReference<Map<String, Object>>() {
                        }));
            } catch (Exception e) {
                log.warn("Failed to deserialize ParserConfig, entityId: {}, error: {}", entity.getId(), e.getMessage());
            }
        }
        return dto;

    }

    /**
     * Sync the document status with the actual status in RAG
     * The sync makes sure that the parsing status is displayed properly
     * The status is only changed to done if the document has chunks and parsing took more than 30 seconds
     */
    /**
     * Sync the document status with the actual status in RAG (enhanced: accepts an adapter from outside)
     */
    private void syncDocumentStatusWithRAG(KnowledgeFilesDTO dto, KnowledgeBaseAdapter adapter) {
        if (dto == null || StringUtils.isBlank(dto.getDocumentId()) || adapter == null) {
            return;
        }

        String documentId = dto.getDocumentId();
        String datasetId = dto.getDatasetId();

        try {
            // Use the typed ListReq with an ID filter to get the status
            DocumentDTO.ListReq listReq = DocumentDTO.ListReq.builder()
                    .id(documentId)
                    .page(1)
                    .pageSize(1)
                    .build();

            PageData<KnowledgeFilesDTO> remoteList = adapter.getDocumentList(datasetId, listReq);

            if (remoteList != null && remoteList.getList() != null && !remoteList.getList().isEmpty()) {
                KnowledgeFilesDTO remoteDto = remoteList.getList().get(0);
                String remoteStatus = remoteDto.getStatus();

                // Core logic that decides whether the status needs a sync
                boolean statusChanged = remoteStatus != null && !remoteStatus.equals(dto.getStatus());
                boolean runChanged = remoteDto.getRun() != null && !remoteDto.getRun().equals(dto.getRun());
                boolean isProcessing = "RUNNING".equals(remoteDto.getRun()) || "UNSTART".equals(remoteDto.getRun());

                // Sync if the status changed, if the run status changed, or if the file is still being parsed (to
                // refresh the progress)
                if (statusChanged || runChanged || isProcessing) {
                    log.info("Shadow sync: status changed={}, parsing={}, document={}, latest status={}, progress={}",
                            statusChanged, isProcessing, documentId, remoteStatus, remoteDto.getProgress());

                    // 1. Sync the DTO in memory
                    dto.setStatus(remoteStatus);
                    dto.setRun(remoteDto.getRun());
                    dto.setProgress(remoteDto.getProgress());
                    dto.setChunkCount(remoteDto.getChunkCount());
                    dto.setTokenCount(remoteDto.getTokenCount());
                    dto.setError(remoteDto.getError());
                    dto.setProcessDuration(remoteDto.getProcessDuration());
                    dto.setThumbnail(remoteDto.getThumbnail());

                    // 2. Sync the local shadow table
                    UpdateWrapper<DocumentEntity> updateWrapper = new UpdateWrapper<DocumentEntity>()
                            .set("status", remoteStatus)
                            .set("run", remoteDto.getRun())
                            .set("progress", remoteDto.getProgress())
                            .set("chunk_count", remoteDto.getChunkCount())
                            .set("token_count", remoteDto.getTokenCount())
                            .set("error", remoteDto.getError())
                            .set("process_duration", remoteDto.getProcessDuration())
                            .set("thumbnail", remoteDto.getThumbnail())
                            .eq("document_id", documentId)
                            .eq("dataset_id", datasetId);

                    // Sync the serialized metadata
                    if (remoteDto.getMetaFields() != null) {
                        try {
                            updateWrapper.set("meta_fields",
                                    objectMapper.writeValueAsString(remoteDto.getMetaFields()));
                        } catch (Exception e) {
                            log.warn("Failed to serialize the metadata for the sync: {}", e.getMessage());
                        }
                    }

                    // Prefer the update time from RAG, so that the local sync does not overwrite the time of the
                    // actual change
                    Date lastUpdate = remoteDto.getUpdatedAt() != null ? remoteDto.getUpdatedAt() : new Date();
                    updateWrapper.set("updated_at", lastUpdate);
                    updateWrapper.set("last_sync_at", new Date()); // Record the sync time of the shadow DB

                    documentDao.update(null, updateWrapper);
                }
            } else {
                // Issue 6: an empty remote list can mean that the document was deleted, or that the adapter call
                // had a problem
                // [Bug Fix] P2: only set CANCEL if the remote side really returned a valid empty list
                // Also update last_sync_at, which together with the P1 cooldown prevents frequent wrong results
                log.warn("Remote sync: RAGFlow returned an empty document list, docId={}, current local status={}",
                        documentId, dto.getRun());
                dto.setRun("CANCEL");
                dto.setError("The document was deleted in the remote service");

                documentDao.update(null, new UpdateWrapper<DocumentEntity>()
                        .set("run", "CANCEL")
                        .set("error", "The document was deleted in the remote service")
                        .set("updated_at", new Date())
                        .set("last_sync_at", new Date())
                        .eq("document_id", documentId));
            }
        } catch (Exception e) {
            // [Bug Fix] P2: do not set CANCEL if the adapter call fails, because network or deserialization
            // problems would then give a wrong result
            // Only log it and retry in the next sync cycle
            log.warn("The adapter call failed while syncing the document status (CANCEL is not set), documentId: {}, error: {}",
                    documentId, e.getMessage());
        }
    }

    @Override
    public DocumentDTO.InfoVO getByDocumentId(String documentId, String datasetId) {
        if (StringUtils.isBlank(documentId) || StringUtils.isBlank(datasetId)) {
            throw new RenException(ErrorCode.RAG_DATASET_ID_AND_MODEL_ID_NOT_NULL);
        }

        log.info("=== Getting the document by documentId ===");
        log.info("documentId: {}, datasetId: {}", documentId, datasetId);

        try {
            // Get the RAG configuration
            Map<String, Object> ragConfig = knowledgeBaseService.getRAGConfigByDatasetId(datasetId);

            // Get the adapter type
            String adapterType = extractAdapterType(ragConfig);

            // Get the adapter instance from the adapter factory
            KnowledgeBaseAdapter adapter = KnowledgeBaseAdapterFactory.getAdapter(adapterType, ragConfig);

            // Get the document details with the adapter
            DocumentDTO.InfoVO info = adapter.getDocumentById(datasetId, documentId);

            if (info != null) {
                log.info("Got the document details, documentId: {}", documentId);
                return info;
            } else {
                throw new RenException(ErrorCode.Knowledge_Base_RECORD_NOT_EXISTS);
            }

        } catch (Exception e) {
            log.error("Failed to get the document by documentId: {}", e.getMessage(), e);
            String errorMessage = e.getMessage() != null ? e.getMessage() : "null";
            if (e instanceof RenException) {
                throw (RenException) e;
            }
            throw new RenException(ErrorCode.RAG_API_ERROR, errorMessage);
        } finally {
            log.info("=== Finished getting the document by documentId ===");
        }
    }

    @Override
    public KnowledgeFilesDTO uploadDocument(String datasetId, MultipartFile file, String name,
            Map<String, Object> metaFields, String chunkMethod,
            Map<String, Object> parserConfig) {
        if (StringUtils.isBlank(datasetId) || file == null || file.isEmpty()) {
            throw new RenException(ErrorCode.PARAMS_GET_ERROR);
        }

        log.info("=== Starting the document upload (strong consistency) ===");

        // 1. Preparation (not in a transaction)
        String fileName = StringUtils.isNotBlank(name) ? name : file.getOriginalFilename();
        if (StringUtils.isBlank(fileName)) {
            throw new RenException(ErrorCode.RAG_FILE_NAME_NOT_NULL);
        }

        log.info("1. Starting the remote upload: datasetId={}, fileName={}", datasetId, fileName);

        // Get the adapter (not in a transaction)
        Map<String, Object> ragConfig = knowledgeBaseService.getRAGConfigByDatasetId(datasetId);
        KnowledgeBaseAdapter adapter = KnowledgeBaseAdapterFactory.getAdapter(extractAdapterType(ragConfig), ragConfig);

        // Build the typed request DTO
        DocumentDTO.UploadReq uploadReq = DocumentDTO.UploadReq.builder()
                .datasetId(datasetId)
                .file(file)
                .name(fileName)
                .metaFields(metaFields)
                .build();

        // Convert the chunking method (String -> Enum)
        if (StringUtils.isNotBlank(chunkMethod)) {
            try {
                uploadReq.setChunkMethod(DocumentDTO.InfoVO.ChunkMethod.valueOf(chunkMethod.toUpperCase()));
            } catch (Exception e) {
                log.warn("Invalid chunking method: {}, using the default configuration of the backend", chunkMethod);
            }
        }

        // Convert the parser configuration (Map -> DTO)
        if (parserConfig != null && !parserConfig.isEmpty()) {
            uploadReq.setParserConfig(objectMapper.convertValue(parserConfig, DocumentDTO.InfoVO.ParserConfig.class));
        }

        // Run the remote upload (slow I/O, outside of the transaction)
        KnowledgeFilesDTO result = adapter.uploadDocument(uploadReq);

        if (result == null || StringUtils.isBlank(result.getDocumentId())) {
            throw new RenException(ErrorCode.RAG_API_ERROR, "The remote upload succeeded but did not return a valid DocumentID");
        }

        // 2. Save locally (called through self, so that the @Transactional proxy is used)
        log.info("2. Saving the local shadow record: documentId={}", result.getDocumentId());
        self.saveDocumentShadow(datasetId, result, fileName, chunkMethod, parserConfig);

        log.info("=== Uploaded the document and saved the shadow record ===");
        return result;
    }

    /**
     * Save the shadow record in one atomic operation (Upsert)
     * If the document_id already exists it is updated, otherwise it is inserted, which avoids conflicts with the
     * UNIQUE constraint
     *
     * @return true if a record was inserted, false if an existing record was updated
     */
    @Transactional(rollbackFor = Exception.class)
    public boolean saveDocumentShadow(String datasetId, KnowledgeFilesDTO result, String originalName, String chunkMethod,
            Map<String, Object> parserConfig) {
        DocumentEntity entity = new DocumentEntity();
        entity.setDatasetId(datasetId);
        entity.setDocumentId(result.getDocumentId());
        entity.setName(StringUtils.isNotBlank(result.getName()) ? result.getName() : originalName);
        entity.setSize(result.getFileSize());
        entity.setType(getFileType(entity.getName()));
        entity.setChunkMethod(chunkMethod);

        if (parserConfig != null) {
            try {
                entity.setParserConfig(objectMapper.writeValueAsString(parserConfig));
            } catch (Exception e) {
                log.warn("Failed to serialize the parser configuration: {}", e.getMessage());
            }
        }

        entity.setStatus(result.getStatus() != null ? result.getStatus() : "1");
        entity.setRun(result.getRun());
        entity.setProgress(result.getProgress());
        entity.setThumbnail(result.getThumbnail());
        entity.setProcessDuration(result.getProcessDuration());
        entity.setSourceType(result.getSourceType());
        entity.setError(result.getError());
        entity.setChunkCount(result.getChunkCount());
        entity.setTokenCount(result.getTokenCount());
        entity.setEnabled(1);

        // Save the metadata
        if (result.getMetaFields() != null) {
            try {
                entity.setMetaFields(objectMapper.writeValueAsString(result.getMetaFields()));
            } catch (Exception e) {
                log.warn("Failed to save the shadow metadata: {}", e.getMessage());
            }
        }

        // Prefer the timestamps from RAG. If there are none, use the local time
        entity.setCreatedAt(result.getCreatedAt() != null ? result.getCreatedAt() : new Date());
        entity.setUpdatedAt(result.getUpdatedAt() != null ? result.getUpdatedAt() : new Date());

        // Upsert: check whether the document_id already exists. If it does, update it, otherwise insert it
        DocumentEntity existing = documentDao.selectOne(
                new QueryWrapper<DocumentEntity>().eq("document_id", entity.getDocumentId()));

        if (existing != null) {
            entity.setId(existing.getId());
            entity.setCreatedAt(existing.getCreatedAt()); // Keep the original creation time
            documentDao.updateById(entity);
            log.info("Updated the shadow record: documentId={}", entity.getDocumentId());
            return false;
        } else {
            documentDao.insert(entity);
            // For a new record, increase the total number of documents of the dataset
            knowledgeBaseService.updateStatistics(datasetId, 1, 0L, 0L);
            log.info("Inserted the shadow record: documentId={}, datasetId={}", entity.getDocumentId(), datasetId);
            return true;
        }
    }

    @Override
    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public void deleteDocuments(String datasetId, DocumentDTO.BatchIdReq req) {
        if (StringUtils.isBlank(datasetId) || req == null || req.getIds() == null || req.getIds().isEmpty()) {
            throw new RenException(ErrorCode.RAG_DATASET_ID_AND_MODEL_ID_NOT_NULL);
        }

        List<String> documentIds = dedupeIds(req.getIds(), "document");
        req.setIds(documentIds);
        log.info("=== Starting to delete documents: datasetId={}, count={} ===", datasetId, documentIds.size());

        // 1. Check the permissions and statuses of all documents first
        List<DocumentEntity> entities = documentDao.selectList(
                new QueryWrapper<DocumentEntity>()
                        .eq("dataset_id", datasetId)
                        .in("document_id", documentIds));

        if (entities.size() != documentIds.size()) {
            log.warn("Some documents do not exist or belong to someone else: expected={}, actual={}", documentIds.size(), entities.size());
            throw new RenException(ErrorCode.NO_PERMISSION);
        }

        long totalChunkDelta = 0;
        long totalTokenDelta = 0;

        for (DocumentEntity entity : entities) {
            // Reject requests to delete documents that are being parsed
            // [Bug Fix] Use the run field (RUNNING) to check for parsing, not the status field.
            // status="1" means "enabled/normal", not "being parsed"
            if ("RUNNING".equals(entity.getRun())) {
                log.warn("Rejected the request to delete a file that is being parsed: docId={}", entity.getDocumentId());
                throw new RenException(ErrorCode.RAG_DOCUMENT_PARSING_DELETE_ERROR);
            }
            totalChunkDelta += entity.getChunkCount() != null ? entity.getChunkCount() : 0L;
            totalTokenDelta += entity.getTokenCount() != null ? entity.getTokenCount() : 0L;
        }

        // 2. Get the adapter (not in a transaction)
        Map<String, Object> ragConfig = knowledgeBaseService.getRAGConfigByDatasetId(datasetId);
        KnowledgeBaseAdapter adapter = KnowledgeBaseAdapterFactory.getAdapter(extractAdapterType(ragConfig), ragConfig);

        // 3. Run the remote deletion
        try {
            adapter.deleteDocument(datasetId, req);
            log.info("The remote batch deletion succeeded");
        } catch (Exception e) {
            log.error("The remote deletion failed, stopping the local cleanup to avoid inconsistent data: {}", e.getMessage());
            throw new RenException(e.getMessage());
        }

        // 4. Clean up the local shadow records in one atomic operation and sync the statistics
        self.deleteDocumentShadows(documentIds, datasetId, totalChunkDelta, totalTokenDelta);

        // 5. Clear the cache
        try {
            String cacheKey = RedisKeys.getKnowledgeBaseCacheKey(datasetId);
            redisUtils.delete(cacheKey);
            log.info("Evicted the dataset cache: {}", cacheKey);
        } catch (Exception e) {
            log.warn("Failed to evict the Redis cache: {}", e.getMessage());
        }

        log.info("=== Finished deleting the documents ===");
    }

    /**
     * Delete the shadow records in one atomic operation and sync the statistics of the parent table
     */
    @Transactional(rollbackFor = Exception.class)
    public void deleteDocumentShadows(List<String> documentIds, String datasetId, Long chunkDelta, Long tokenDelta) {
        // 1. Physically delete the records
        int deleted = documentDao.delete(
                new QueryWrapper<DocumentEntity>()
                        .eq("dataset_id", datasetId)
                        .in("document_id", documentIds));

        if (deleted > 0) {
            // 2. Update the statistics of the dataset
            knowledgeBaseService.updateStatistics(datasetId, -documentIds.size(), -chunkDelta, -tokenDelta);
            log.info("Subtracted from the dataset statistics: datasetId={}, chunks={}, tokens={}", datasetId, chunkDelta, tokenDelta);
        }
    }

    /**
     * Get the file type. Supports the four document types of RAG
     */
    private String getFileType(String fileName) {
        if (StringUtils.isBlank(fileName)) {
            log.warn("The file name is empty, returning the type unknown");
            return "unknown";
        }

        try {
            int lastDotIndex = fileName.lastIndexOf('.');
            if (lastDotIndex > 0 && lastDotIndex < fileName.length() - 1) {
                String extension = fileName.substring(lastDotIndex + 1).toLowerCase();

                // Document types
                String[] documentTypes = { "pdf", "doc", "docx", "txt", "md", "mdx" };
                String[] spreadsheetTypes = { "csv", "xls", "xlsx" };
                String[] presentationTypes = { "ppt", "pptx" };

                // Check for document types
                for (String type : documentTypes) {
                    if (type.equals(extension)) {
                        return "document";
                    }
                }

                // Check for table types
                for (String type : spreadsheetTypes) {
                    if (type.equals(extension)) {
                        return "spreadsheet";
                    }
                }
                // Check for slide types
                for (String type : presentationTypes) {
                    if (type.equals(extension)) {
                        return "presentation";
                    }
                }
                // Return the original extension as the file type
                return extension;
            }
            return "unknown";
        } catch (Exception e) {
            log.error("Failed to get the file type: ", e);
            return "unknown";
        }
    }

    /**
     * Get the adapter type from the RAG configuration
     */
    private String extractAdapterType(Map<String, Object> config) {
        if (config == null) {
            throw new RenException(ErrorCode.RAG_CONFIG_NOT_FOUND);
        }

        // Get the type field from the configuration
        String adapterType = (String) config.get("type");
        if (StringUtils.isBlank(adapterType)) {
            throw new RenException(ErrorCode.RAG_ADAPTER_TYPE_NOT_FOUND);
        }

        // Check whether the adapter type is registered
        if (!KnowledgeBaseAdapterFactory.isAdapterTypeRegistered(adapterType)) {
            throw new RenException(ErrorCode.RAG_ADAPTER_TYPE_NOT_SUPPORTED, "The adapter type is not registered: " + adapterType);
        }

        return adapterType;
    }

    @Override
    public boolean parseDocuments(String datasetId, List<String> documentIds) {
        if (StringUtils.isBlank(datasetId) || documentIds == null || documentIds.isEmpty()) {
            throw new RenException(ErrorCode.RAG_DATASET_ID_AND_MODEL_ID_NOT_NULL);
        }

        log.info("=== Starting to parse documents (chunking) ===");
        log.info("datasetId: {}, documentIds: {}", datasetId, documentIds);

        try {
            // Get the RAG configuration
            Map<String, Object> ragConfig = knowledgeBaseService.getRAGConfigByDatasetId(datasetId);

            // Get the adapter type
            String adapterType = extractAdapterType(ragConfig);

            // Get the knowledge base adapter
            KnowledgeBaseAdapter adapter = KnowledgeBaseAdapterFactory.getAdapter(adapterType, ragConfig);

            log.debug("Parameters for parsing documents: documentIds: {}", documentIds);

            // Parse the documents with the adapter
            boolean result = adapter.parseDocuments(datasetId, documentIds);

            if (result) {
                log.info("Sent the command to parse the documents, now syncing the status in the local shadow DB, datasetId: {}, documentIds: {}", datasetId, documentIds);
                // After the command succeeds, set the local shadow status to RUNNING and parsing (1) immediately,
                // so that the Local-First list shows it right away
                documentDao.update(null, new UpdateWrapper<DocumentEntity>()
                        .set("run", "RUNNING")
                        .set("status", "1")
                        .set("updated_at", new Date())
                        .eq("dataset_id", datasetId)
                        .in("document_id", documentIds));

                log.info("The local status of the documents is now RUNNING");
            } else {
                log.error("Failed to parse the documents, datasetId: {}, documentIds: {}", datasetId, documentIds);
                throw new RenException(ErrorCode.RAG_API_ERROR, "Failed to parse the documents");
            }

            return result;

        } catch (Exception e) {
            log.error("Failed to parse the documents: {}", e.getMessage(), e);
            String errorMessage = e.getMessage() != null ? e.getMessage() : "null";
            if (e instanceof RenException) {
                throw (RenException) e;
            }
            throw new RenException(ErrorCode.RAG_API_ERROR, errorMessage);
        } finally {
            log.info("=== Finished parsing documents ===");
        }
    }

    @Override
    public ChunkDTO.ListVO listChunks(String datasetId, String documentId, ChunkDTO.ListReq req) {
        if (StringUtils.isBlank(datasetId) || StringUtils.isBlank(documentId)) {
            throw new RenException(ErrorCode.RAG_DATASET_ID_AND_MODEL_ID_NOT_NULL);
        }

        log.info("=== Starting to list chunks: datasetId={}, documentId={}, req={} ===", datasetId, documentId, req);

        try {
            Map<String, Object> ragConfig = knowledgeBaseService.getRAGConfigByDatasetId(datasetId);
            KnowledgeBaseAdapter adapter = KnowledgeBaseAdapterFactory.getAdapter(extractAdapterType(ragConfig),
                    ragConfig);

            ChunkDTO.ListVO result = adapter.listChunks(datasetId, documentId, req);
            log.info("Got the chunk list: datasetId={}, total={}", datasetId, result.getTotal());
            return result;
        } catch (Exception e) {
            log.error("Failed to list the chunks: {}", e.getMessage(), e);
            String errorMessage = e.getMessage() != null ? e.getMessage() : "null";
            if (e instanceof RenException) {
                throw (RenException) e;
            }
            throw new RenException(ErrorCode.RAG_API_ERROR, errorMessage);
        } finally {
            log.info("=== Finished listing chunks ===");
        }
    }

    /**
     * Maximum number of IDs in a retrieval request. Stops a very long list from ending up in an IN query and using
     * too many resources.
     */
    private static final int MAX_BATCH_IDS = 100;

    /**
     * Removes duplicates, without a length limit. Deleting documents in a batch can include all documents of a
     * knowledge base.
     */
    private List<String> dedupeIds(List<String> ids, String label) {
        if (CollectionUtils.isEmpty(ids)) {
            throw new RenException(ErrorCode.NOT_NULL, label);
        }
        List<String> distinct = ids.stream().filter(StringUtils::isNotBlank).distinct().toList();
        if (distinct.isEmpty()) {
            throw new RenException(ErrorCode.NOT_NULL, label);
        }
        return distinct;
    }

    /**
     * Removes duplicates and limits the length. Empty values give a readable error.
     */
    private List<String> normalizeIds(List<String> ids, String label) {
        List<String> distinct = dedupeIds(ids, label);
        if (distinct.size() > MAX_BATCH_IDS) {
            throw new RenException(ErrorCode.PARAM_VALIDATE_FAILED, label + " IDs exceed the limit of " + MAX_BATCH_IDS);
        }
        return distinct;
    }

    /**
     * Check the owner of each document_id. The dataset_id in the shadow table is the ID on the RAG side, so
     * allowedDatasetIds must use the same IDs.
     */
    private void validateDocumentIds(List<String> documentIds, Collection<String> allowedDatasetIds) {
        if (CollectionUtils.isEmpty(documentIds)) {
            return;
        }
        Map<String, String> datasetByDocument = new HashMap<>();
        for (DocumentEntity entity : documentDao.selectList(
                new QueryWrapper<DocumentEntity>().in("document_id", documentIds))) {
            datasetByDocument.putIfAbsent(entity.getDocumentId(), entity.getDatasetId());
        }
        for (String documentId : documentIds) {
            String ownerDatasetId = datasetByDocument.get(documentId);
            // If a document is not in the shadow table, its owner cannot be confirmed, so it is always rejected
            if (ownerDatasetId == null) {
                throw new RenException(ErrorCode.PARAM_VALIDATE_FAILED, "The document does not exist or is not synced");
            }
            if (!allowedDatasetIds.contains(ownerDatasetId)) {
                throw new RenException(ErrorCode.NO_PERMISSION);
            }
        }
    }

    /**
     * Identity of the server: type + base_url + api_key. Only compared in memory, never written to logs or
     * exception messages.
     */
    private String ragServerFingerprint(Map<String, Object> config) {
        String baseUrl = configValue(config, "base_url", "baseUrl");
        String apiKey = configValue(config, "api_key", "apiKey");
        if (StringUtils.isBlank(baseUrl)) {
            throw new RenException(ErrorCode.RAG_API_ERROR_URL_NULL);
        }
        if (StringUtils.isBlank(apiKey)) {
            throw new RenException(ErrorCode.RAG_API_ERROR_API_KEY_NULL);
        }
        String type = config.get("type") == null ? "" : String.valueOf(config.get("type"));
        return type + "\u0001" + baseUrl.trim() + "\u0001" + apiKey.trim();
    }

    /**
     * Supports both snake_case and camelCase key names.
     */
    private String configValue(Map<String, Object> config, String snakeKey, String camelKey) {
        Object value = config.containsKey(snakeKey) ? config.get(snakeKey) : config.get(camelKey);
        return value == null ? "" : String.valueOf(value);
    }

    private Map<String, Object> getRetrievalConfig(List<String> requestedIds, RetrievalDTO.TestReq req) {
        Long userId = SecurityUser.getUserId();
        // The IDs in the request can be a dataset_id or a local primary key. One query checks the owner and
        // normalizes them
        Map<String, KnowledgeBaseDTO> byRequestId = new HashMap<>();
        for (KnowledgeBaseDTO dataset : knowledgeBaseService.getByDatasetIdList(requestedIds)) {
            if (dataset.getId() != null) {
                byRequestId.put(dataset.getId(), dataset);
            }
            if (dataset.getDatasetId() != null) {
                byRequestId.put(dataset.getDatasetId(), dataset);
            }
        }

        List<String> datasetIds = new ArrayList<>();
        Set<String> modelIds = new LinkedHashSet<>();
        for (String requestedId : requestedIds) {
            KnowledgeBaseDTO dataset = byRequestId.get(requestedId);
            if (userId == null || dataset == null || StringUtils.isBlank(dataset.getDatasetId())
                    || !userId.equals(dataset.getCreator())) {
                throw new RenException(ErrorCode.NO_PERMISSION);
            }
            if (StringUtils.isBlank(dataset.getRagModelId())) {
                throw new RenException(ErrorCode.RAG_CONFIG_NOT_FOUND);
            }
            if (!datasetIds.contains(dataset.getDatasetId())) {
                datasetIds.add(dataset.getDatasetId());
            }
            modelIds.add(dataset.getRagModelId());
        }

        // Write back the normalized IDs, used later to check who owns the documents
        req.setDatasetIds(datasetIds);

        // One search uses only one configuration. Several configurations of the same instance can be searched
        // together
        Map<String, Object> ragConfig = null;
        String fingerprint = null;
        for (String modelId : modelIds) {
            Map<String, Object> config = knowledgeBaseService.getRAGConfig(modelId);
            String current = ragServerFingerprint(config);
            if (ragConfig == null) {
                ragConfig = config;
                fingerprint = current;
            } else if (!fingerprint.equals(current)) {
                throw new RenException(ErrorCode.PARAMS_GET_ERROR);
            }
        }
        return ragConfig;
    }

    @Override
    public RetrievalDTO.ResultVO retrievalTest(RetrievalDTO.TestReq req) {
        // Check the parameters and owner outside of the try block, so that a 4xx error is not logged as a failed
        // RAG call
        List<String> requestedIds = normalizeIds(req.getDatasetIds(), "knowledge base");
        if (!CollectionUtils.isEmpty(req.getDocumentIds())) {
            req.setDocumentIds(normalizeIds(req.getDocumentIds(), "document"));
        }

        log.info("=== Starting the retrieval test: datasetIds={}, question={} ===", requestedIds, req.getQuestion());

        Map<String, Object> ragConfig = getRetrievalConfig(requestedIds, req);
        validateDocumentIds(req.getDocumentIds(), req.getDatasetIds());

        try {
            KnowledgeBaseAdapter adapter = KnowledgeBaseAdapterFactory.getAdapter(extractAdapterType(ragConfig),
                    ragConfig);

            RetrievalDTO.ResultVO result = adapter.retrievalTest(req);
            log.info("The retrieval test succeeded: total={}", result != null ? result.getTotal() : 0);
            return result;
        } catch (Exception e) {
            log.error("The retrieval test failed: {}", e.getMessage(), e);
            String errorMessage = e.getMessage() != null ? e.getMessage() : "null";
            if (e instanceof RenException) {
                throw (RenException) e;
            }
            throw new RenException(ErrorCode.RAG_API_ERROR, errorMessage);
        } finally {
            log.info("=== Finished the retrieval test ===");
        }
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void deleteDocumentsByDatasetId(String datasetId) {
        log.info("Deleting all documents of the dataset: datasetId={}", datasetId);
        List<DocumentEntity> list = documentDao
                .selectList(new QueryWrapper<DocumentEntity>().eq("dataset_id", datasetId));
        if (list == null || list.isEmpty())
            return;

        List<String> docIds = list.stream().map(DocumentEntity::getDocumentId).toList();

        // Call the existing delete logic (including the physical deletion in RAG)
        DocumentDTO.BatchIdReq req = DocumentDTO.BatchIdReq.builder().ids(docIds).build();
        this.deleteDocuments(datasetId, req);
    }

    @Override
    public int syncDocumentsFromRAG(String datasetId) {
        log.info("=== Starting to sync all documents from RAGFlow to the local shadow table: datasetId={} ===", datasetId);

        // 1. Get the adapter
        Map<String, Object> ragConfig = knowledgeBaseService.getRAGConfigByDatasetId(datasetId);
        KnowledgeBaseAdapter adapter = KnowledgeBaseAdapterFactory.getAdapter(extractAdapterType(ragConfig), ragConfig);

        // 2. Get all remote documents page by page
        List<KnowledgeFilesDTO> allRemoteDocs = new ArrayList<>();
        int pageNum = 1;
        int pageSize = 100;
        long totalRemote = Long.MAX_VALUE;

        while ((long) (pageNum - 1) * pageSize < totalRemote) {
            DocumentDTO.ListReq req = DocumentDTO.ListReq.builder()
                    .page(pageNum)
                    .pageSize(pageSize)
                    .build();
            PageData<KnowledgeFilesDTO> remotePage = adapter.getDocumentList(datasetId, req);
            if (remotePage == null || remotePage.getList() == null || remotePage.getList().isEmpty()) {
                break;
            }
            allRemoteDocs.addAll(remotePage.getList());
            totalRemote = remotePage.getTotal();
            pageNum++;
        }

        // 3. Get the existing local documents
        List<DocumentEntity> localDocs = documentDao.selectList(
                new QueryWrapper<DocumentEntity>().eq("dataset_id", datasetId));
        Set<String> localDocIds = localDocs.stream()
                .map(DocumentEntity::getDocumentId)
                .collect(Collectors.toSet());

        // 4. Set of the remote document IDs
        Set<String> remoteDocIds = allRemoteDocs.stream()
                .map(KnowledgeFilesDTO::getDocumentId)
                .filter(id -> id != null)
                .collect(Collectors.toSet());

        // 5. Add: insert the documents that exist remotely but not locally
        List<KnowledgeFilesDTO> newDocs = allRemoteDocs.stream()
                .filter(doc -> doc.getDocumentId() != null && !localDocIds.contains(doc.getDocumentId()))
                .collect(Collectors.toList());

        int syncCount = 0;
        if (!newDocs.isEmpty()) {
            for (KnowledgeFilesDTO doc : newDocs) {
                try {
                    self.saveDocumentShadow(datasetId, doc, doc.getName(), doc.getChunkMethod(), doc.getParserConfig());
                    // Sync the existing remote token and chunk statistics
                    Long tokenCount = doc.getTokenCount() != null ? doc.getTokenCount() : 0L;
                    long chunkCount = doc.getChunkCount() != null ? doc.getChunkCount().longValue() : 0L;
                    if (tokenCount > 0 || chunkCount > 0) {
                        knowledgeBaseService.updateStatistics(datasetId, 0, chunkCount, tokenCount);
                    }
                    syncCount++;
                } catch (Exception e) {
                    log.warn("Failed to sync the shadow record of one document: docId={}, error={}", doc.getDocumentId(), e.getMessage());
                }
            }
            log.info("Added {} document shadow records from RAGFlow, datasetId={}", syncCount, datasetId);
        }

        // 6. Clean up: delete the shadow records that no longer exist remotely
        List<DocumentEntity> deletedDocs = localDocs.stream()
                .filter(entity -> !remoteDocIds.contains(entity.getDocumentId()))
                .collect(Collectors.toList());

        if (!deletedDocs.isEmpty()) {
            List<String> deletedDocIds = new ArrayList<>();
            long totalChunkDelta = 0;
            long totalTokenDelta = 0;

            for (DocumentEntity entity : deletedDocs) {
                deletedDocIds.add(entity.getDocumentId());
                totalChunkDelta += entity.getChunkCount() != null ? entity.getChunkCount() : 0L;
                totalTokenDelta += entity.getTokenCount() != null ? entity.getTokenCount() : 0L;
            }
            try {
                self.deleteDocumentShadows(deletedDocIds, datasetId, totalChunkDelta, totalTokenDelta);
                log.info("Cleaned up the shadow records deleted remotely: {}, datasetId={}", deletedDocs.size(), datasetId);
            } catch (Exception e) {
                log.warn("Failed to clean up the shadow records deleted remotely: datasetId={}, error={}", datasetId, e.getMessage());
            }
        }

        // 7. Full update: for documents that exist on both sides, sync all fields from the remote side
        // Covers cases such as RAGFlow reusing a documentId for a new upload, or metadata changed by editing
        // remotely
        Map<String, KnowledgeFilesDTO> remoteDocMap = allRemoteDocs.stream()
                .filter(doc -> doc.getDocumentId() != null)
                .collect(Collectors.toMap(KnowledgeFilesDTO::getDocumentId, doc -> doc, (a, b) -> b));

        Map<String, DocumentEntity> localDocMap = localDocs.stream()
                .collect(Collectors.toMap(DocumentEntity::getDocumentId, e -> e, (a, b) -> b));

        int updateCount = 0;
        for (Map.Entry<String, KnowledgeFilesDTO> entry : remoteDocMap.entrySet()) {
            String docId = entry.getKey();
            DocumentEntity local = localDocMap.get(docId);
            if (local == null) {
                continue; // Not in the local table, handled by step 5
            }
            KnowledgeFilesDTO remote = entry.getValue();

            // Update all fields (from the remote side), so that the local data matches RAGFlow exactly
            UpdateWrapper<DocumentEntity> updateWrapper = new UpdateWrapper<DocumentEntity>()
                    .set("run", remote.getRun())
                    .set("status", remote.getStatus() != null ? remote.getStatus() : local.getStatus())
                    .set("progress", remote.getProgress())
                    .set("chunk_count", remote.getChunkCount())
                    .set("token_count", remote.getTokenCount())
                    .set("size", remote.getFileSize())
                    .set("error", remote.getError())
                    .set("process_duration", remote.getProcessDuration())
                    .set("updated_at", new Date())
                    .set("last_sync_at", new Date())
                    .eq("document_id", docId)
                    .eq("dataset_id", datasetId);

            if (remote.getName() != null) {
                updateWrapper.set("name", remote.getName());
            }
            if (remote.getThumbnail() != null) {
                updateWrapper.set("thumbnail", remote.getThumbnail());
            }
            if (remote.getMetaFields() != null) {
                try {
                    updateWrapper.set("meta_fields", objectMapper.writeValueAsString(remote.getMetaFields()));
                } catch (Exception e) {
                    log.warn("Failed to serialize the metadata for the sync update: docId={}, error={}", docId, e.getMessage());
                }
            }

            documentDao.update(null, updateWrapper);

            // Sync the difference in the statistics (correct the parent table if the chunk or token count changed)
            Long remoteTokenCount = remote.getTokenCount() != null ? remote.getTokenCount() : 0L;
            Long localTokenCount = local.getTokenCount() != null ? local.getTokenCount() : 0L;
            long remoteChunkCount = remote.getChunkCount() != null ? remote.getChunkCount().longValue() : 0L;
            long localChunkCount = local.getChunkCount() != null ? local.getChunkCount().longValue() : 0L;
            long tokenDelta = remoteTokenCount - localTokenCount;
            long chunkDelta = remoteChunkCount - localChunkCount;
            if (tokenDelta != 0 || chunkDelta != 0) {
                knowledgeBaseService.updateStatistics(datasetId, 0, chunkDelta, tokenDelta);
                log.info("Shadow update: corrected the knowledge base statistics, docId={}, chunkDelta={}, tokenDelta={}", docId, chunkDelta, tokenDelta);
            }

            updateCount++;
        }

        if (syncCount == 0 && deletedDocs.isEmpty() && updateCount == 0) {
            log.info("The local shadow table is fully in sync with RAGFlow, datasetId={}", datasetId);
        } else {
            log.info("Sync finished: added={}, cleaned up={}, updated={}, datasetId={}", syncCount, deletedDocs.size(), updateCount, datasetId);
        }

        return syncCount;
    }

    @Override
    public void syncRunningDocuments() {
        // 1. Get all documents with the status RUNNING
        List<DocumentEntity> runningDocs = documentDao.selectList(
                new QueryWrapper<DocumentEntity>()
                        .eq("run", "RUNNING")
                        .eq("status", "1") // Only sync the enabled documents
        );

        if (runningDocs == null || runningDocs.isEmpty()) {
            return;
        }

        log.info("Scheduled task: found {} documents being parsed, starting to sync...", runningDocs.size());

        // 2. Group by DatasetID, to reuse the adapter
        Map<String, List<DocumentEntity>> groupedDocs = runningDocs.stream()
                .collect(Collectors.groupingBy(DocumentEntity::getDatasetId));

        groupedDocs.forEach((datasetId, docs) -> {
            KnowledgeBaseAdapter adapter = null;
            try {
                // Initialize the adapter (only once per dataset)
                Map<String, Object> ragConfig = knowledgeBaseService.getRAGConfigByDatasetId(datasetId);
                adapter = KnowledgeBaseAdapterFactory.getAdapter(extractAdapterType(ragConfig), ragConfig);
            } catch (Exception e) {
                log.warn("Could not initialize the adapter for the dataset {}, skipping the sync: {}", datasetId, e.getMessage());
                return;
            }

            for (DocumentEntity doc : docs) {
                try {
                    // Build a temporary DTO for the sync method
                    KnowledgeFilesDTO dto = convertEntityToDTO(doc);
                    // Remember the number of tokens before the sync
                    Long oldTokenCount = dto.getTokenCount() != null ? dto.getTokenCount() : 0L;

                    syncDocumentStatusWithRAG(dto, adapter);

                    // 3. [Key Fix] Calculate the change and update the knowledge base statistics
                    Long newTokenCount = dto.getTokenCount() != null ? dto.getTokenCount() : 0L;
                    Long tokenDelta = newTokenCount - oldTokenCount;

                    // Only update the statistics if the status changed to SUCCESS and the number of tokens changed
                    if (tokenDelta != 0) {
                        knowledgeBaseService.updateStatistics(datasetId, 0, 0L, tokenDelta);
                        log.info("Scheduled task: corrected the knowledge base statistics, docId={}, tokenDelta={}", dto.getDocumentId(), tokenDelta);
                    }
                } catch (Exception e) {
                    log.error("Failed to sync the document {}: {}", doc.getDocumentId(), e.getMessage());
                }
            }
        });
    }
}
