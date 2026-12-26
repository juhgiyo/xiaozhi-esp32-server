package xiaozhi.modules.knowledge.service.impl;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import xiaozhi.modules.knowledge.service.KnowledgeBaseService;
import xiaozhi.modules.knowledge.service.KnowledgeFilesService;
import xiaozhi.modules.knowledge.service.KnowledgeManagerService;

import java.util.List;

@Service
@Slf4j
@RequiredArgsConstructor
public class KnowledgeManagerServiceImpl implements KnowledgeManagerService {

    private final KnowledgeBaseService knowledgeBaseService;
    private final KnowledgeFilesService knowledgeFilesService;

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void deleteDatasetWithFiles(String datasetId) {
        log.info("=== Starting the cascading delete: datasetId={} ===", datasetId);

        // 1. Call the file service first, to delete all documents of the dataset (including RAGFlow)
        log.info("Step 1: deleting the related documents...");
        knowledgeFilesService.deleteDocumentsByDatasetId(datasetId);

        // 2. Then call the knowledge base service, to remove the dataset completely (including RAGFlow)
        log.info("Step 2: deleting the dataset itself...");
        knowledgeBaseService.deleteByDatasetId(datasetId);

        log.info("=== Finished the cascading delete: datasetId={} ===", datasetId);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void batchDeleteDatasetsWithFiles(List<String> datasetIds) {
        if (datasetIds == null || datasetIds.isEmpty())
            return;
        log.info("=== Starting the cascading delete of several knowledge bases: count={} ===", datasetIds.size());
        for (String id : datasetIds) {
            deleteDatasetWithFiles(id);
        }
    }
}
