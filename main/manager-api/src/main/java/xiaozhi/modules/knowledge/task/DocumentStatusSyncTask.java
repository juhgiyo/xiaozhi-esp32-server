package xiaozhi.modules.knowledge.task;

import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import lombok.AllArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import xiaozhi.modules.knowledge.service.KnowledgeFilesService;

/**
 * Scheduled task that syncs the status of the knowledge base documents
 * 
 * What it does:
 * 1. Finds the documents with the status "RUNNING" (being parsed)
 * 2. Gets their latest status from RAGFlow
 * 3. Updates the database when the status changes (RUNNING -> SUCCESS/FAIL)
 * 4. [Key] Updates the knowledge base statistics (TokenCount) after a document is parsed
 */
@Component
@AllArgsConstructor
@Slf4j
public class DocumentStatusSyncTask {

    private final KnowledgeFilesService knowledgeFilesService;

    /**
     * Sync every 30 seconds.
     * fixedDelay starts the next run 30 seconds after the last one has finished, so that runs do not pile up
     */
    @Scheduled(fixedDelay = 30000)
    public void syncRunningDocuments() {
        try {
            // log.debug("Starting the document status sync task...");
            knowledgeFilesService.syncRunningDocuments();
        } catch (Exception e) {
            log.error("Error in the document status sync task", e);
        }
    }
}
