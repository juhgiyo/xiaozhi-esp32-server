package xiaozhi.modules.knowledge.dto.document;

import lombok.*;
import io.swagger.v3.oas.annotations.media.Schema;
import java.io.Serializable;
import java.util.List;
import java.util.Map;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonAlias;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import jakarta.validation.constraints.*;

/**
 * Combined DTO for document management
 */
@Schema(description = "Combined DTO for document management")
@JsonIgnoreProperties(ignoreUnknown = true)
public class DocumentDTO {

    /**
     * Parameters for uploading a document
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Parameters for uploading a document")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class UploadReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Knowledge base ID (required, says where the document belongs)", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("dataset_id")
        @NotBlank(message = "The knowledge base ID cannot be empty")
        private String datasetId;

        @Schema(description = "File name (replaces the original file name if set)")
        private String name;

        @Schema(description = "Chunking method")
        @JsonProperty("chunk_method")
        private DocumentDTO.InfoVO.ChunkMethod chunkMethod;

        @Schema(description = "Parsing parameters")
        @JsonProperty("parser_config")
        private DocumentDTO.InfoVO.ParserConfig parserConfig;

        @Schema(description = "Virtual folder path (default /)")
        @JsonProperty("parent_path")
        private String parentPath;

        @Schema(description = "Metadata fields")
        @JsonProperty("meta")
        private Map<String, Object> metaFields;

        @Schema(description = "Binary stream of the file (supports PDF, DOCX, TXT, MD, and other formats)", requiredMode = Schema.RequiredMode.REQUIRED)
        @NotNull(message = "The uploaded file cannot be empty")
        private org.springframework.web.multipart.MultipartFile file;
    }

    /**
     * Parameters for updating a document
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Parameters for updating a document")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class UpdateReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "New document name (must include the file extension, and the original type cannot be changed)")
        private String name;

        @Schema(description = "Enabled state (true: enabled, false: disabled. A disabled document is left out of searches)")
        private Boolean enabled;

        @Schema(description = "New parsing method (changing it resets the parsing status)")
        @JsonProperty("chunk_method")
        private InfoVO.ChunkMethod chunkMethod;

        @Schema(description = "New detailed parser configuration (should match chunk_method)")
        @JsonProperty("parser_config")
        private InfoVO.ParserConfig parserConfig;
    }

    /**
     * Parameters for listing documents
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Parameters for listing documents")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ListReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Page number (default: 1)")
        private Integer page;

        @Schema(description = "Number of records per page (default: 30)")
        @JsonProperty("page_size")
        private Integer pageSize;

        @Schema(description = "Sort field (options: create_time, name, size. Default: create_time)")
        private String orderby;

        @Schema(description = "Whether to sort in descending order (true: newest/largest first, false: oldest/smallest first. Default: true)")
        private Boolean desc;

        @Schema(description = "Exact filter: document ID")
        private String id;

        @Schema(description = "Exact filter: full document name (with extension)")
        private String name;

        @Schema(description = "Partial match: keyword in the document name")
        private String keywords;

        @Schema(description = "Filter: list of file extensions (such as ['pdf', 'docx'])")
        private List<String> suffix;

        @Schema(description = "Filter: list of run statuses")
        private List<InfoVO.RunStatus> run;

        @Schema(description = "Filter: earliest creation time (timestamp in milliseconds)")
        @JsonProperty("create_time_from")
        private Long createTimeFrom;

        @Schema(description = "Filter: latest creation time (timestamp in milliseconds)")
        @JsonProperty("create_time_to")
        private Long createTimeTo;
    }

    /**
     * Parameters for batch operations on documents (such as deleting and parsing)
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Parameters for batch operations on documents")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class BatchIdReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "List of document IDs", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("ids") // document_ids could also be supported for compatibility, but the name used here is always ids
        @JsonAlias("document_ids")
        @NotEmpty(message = "The list of document IDs cannot be empty")
        private List<String> ids;
    }

    /**
     * Knowledge base document VO
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Knowledge base document")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class InfoVO implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Document ID (unique)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String id;

        @Schema(description = "Document thumbnail (Base64 or link)")
        private String thumbnail;

        @Schema(description = "ID of the knowledge base it belongs to", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("dataset_id")
        private String datasetId;

        @Schema(description = "Parsing method of the document (decides how it is split into chunks)")
        @JsonProperty("chunk_method")
        private ChunkMethod chunkMethod;

        @Schema(description = "ID of the related ETL pipeline (if any)")
        @JsonProperty("pipeline_id")
        private String pipelineId;

        @Schema(description = "Detailed configuration of the document parser")
        @JsonProperty("parser_config")
        private ParserConfig parserConfig;

        @Schema(description = "Source type (such as local, s3, url)")
        @JsonProperty("source_type")
        private String sourceType;

        @Schema(description = "File type of the document (such as pdf, docx, txt)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String type;

        @Schema(description = "User ID of the creator")
        @JsonProperty("created_by")
        private String createdBy;

        @Schema(description = "Document name (with extension)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String name;

        @Schema(description = "Storage path or location of the file")
        private String location;

        @Schema(description = "File size in bytes")
        private Long size;

        @Schema(description = "Total number of tokens (counted after parsing)")
        @JsonProperty("token_count")
        private Long tokenCount;

        @Schema(description = "Total number of chunks")
        @JsonProperty("chunk_count")
        private Long chunkCount;

        @Schema(description = "Parsing progress (0.0 ~ 1.0, where 1.0 is finished)")
        private Double progress;

        @Schema(description = "Description of the current progress, or the error message")
        @JsonProperty("progress_msg")
        private String progressMsg;

        @Schema(description = "Time when processing started (RAGFlow returns the RFC1123 format)")
        @JsonProperty("process_begin_at")
        private String processBeginAt;

        @Schema(description = "Total processing time in seconds")
        @JsonProperty("process_duration")
        private Double processDuration;

        @Schema(description = "Custom metadata fields (key-value pairs)")
        @JsonProperty("meta_fields")
        private Map<String, Object> metaFields;

        @Schema(description = "File extension (without the dot)")
        private String suffix;

        @Schema(description = "Run status of the document parsing")
        private RunStatus run;

        @Schema(description = "Availability of the document (1: enabled/normal, 0: disabled/invalid)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String status;

        @Schema(description = "Creation time (timestamp in milliseconds)", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("create_time")
        private Long createTime;

        @Schema(description = "Creation date (RAGFlow returns the RFC1123 format)")
        @JsonProperty("create_date")
        private String createDate;

        @Schema(description = "Last update time (timestamp in milliseconds)")
        @JsonProperty("update_time")
        private Long updateTime;

        @Schema(description = "Last update date (RAGFlow returns the RFC1123 format)")
        @JsonProperty("update_date")
        private String updateDate;

        /**
         * Parsing methods (ChunkMethod)
         */
        public enum ChunkMethod {
            @Schema(description = "General mode: for most plain text and mixed documents")
            @JsonProperty("naive")
            NAIVE,
            @Schema(description = "Manual mode: users can edit the chunks by hand")
            @JsonProperty("manual")
            MANUAL,
            @Schema(description = "Q&A mode: optimized for documents in Q&A format")
            @JsonProperty("qa")
            QA,
            @Schema(description = "Table mode: optimized for tables such as Excel or CSV")
            @JsonProperty("table")
            TABLE,
            @Schema(description = "Paper mode: optimized for the layout of academic papers")
            @JsonProperty("paper")
            PAPER,
            @Schema(description = "Book mode: optimized for the chapter structure of books")
            @JsonProperty("book")
            BOOK,
            @Schema(description = "Law mode: optimized for the structure of legal texts")
            @JsonProperty("laws")
            LAWS,
            @Schema(description = "Presentation mode: optimized for presentations such as PPT")
            @JsonProperty("presentation")
            PRESENTATION,
            @Schema(description = "Picture mode: runs OCR on images and describes them")
            @JsonProperty("picture")
            PICTURE,
            @Schema(description = "One mode: treats the whole document as one chunk")
            @JsonProperty("one")
            ONE,
            @Schema(description = "Knowledge graph mode: extracts entities and relations to build a graph")
            @JsonProperty("knowledge_graph")
            KNOWLEDGE_GRAPH,
            @Schema(description = "Email mode: optimized for the email format")
            @JsonProperty("email")
            EMAIL;
        }

        /**
         * Run statuses (RunStatus)
         */
        public enum RunStatus {
            @Schema(description = "Not started: waiting in the parsing queue")
            @JsonProperty("UNSTART")
            UNSTART,
            @Schema(description = "Running: parsing or indexing")
            @JsonProperty("RUNNING")
            RUNNING,
            @Schema(description = "Canceled: canceled by the user")
            @JsonProperty("CANCEL")
            CANCEL,
            @Schema(description = "Done: parsed successfully")
            @JsonProperty("DONE")
            DONE,
            @Schema(description = "Failed: an error occurred while parsing")
            @JsonProperty("FAIL")
            FAIL;
        }

        /**
         * Layout recognition models
         */
        public enum LayoutRecognize {
            @Schema(description = "Deep document understanding model: for complex layouts")
            @JsonProperty("DeepDOC")
            DeepDOC,
            @Schema(description = "Simple rule-based model: for plain text")
            @JsonProperty("Simple")
            Simple;
        }

        @Data
        @Builder
        @NoArgsConstructor
        @AllArgsConstructor
        @Schema(description = "Parameters of the document parser")
        @JsonIgnoreProperties(ignoreUnknown = true)
        public static class ParserConfig implements Serializable {
            private static final long serialVersionUID = 1L;

            @Schema(description = "Maximum number of tokens per chunk (suggested: 512, 1024, 2048)")
            @JsonProperty("chunk_token_num")
            private Integer chunkTokenNum;

            @Schema(description = "Delimiter (supports escape characters, such as \\n)")
            private String delimiter;

            @Schema(description = "Layout recognition model (DeepDOC/Simple)")
            @JsonProperty("layout_recognize")
            private LayoutRecognize layoutRecognize;

            @Schema(description = "Whether to convert Excel to HTML tables")
            @JsonProperty("html4excel")
            private Boolean html4excel;

            @Schema(description = "Number of keywords to extract automatically (0 for none)")
            @JsonProperty("auto_keywords")
            private Integer autoKeywords;

            @Schema(description = "Number of questions to generate automatically (0 for none)")
            @JsonProperty("auto_questions")
            private Integer autoQuestions;

            @Schema(description = "Number of tags to generate automatically")
            @JsonProperty("topn_tags")
            private Integer topnTags;

            @Schema(description = "Advanced RAPTOR index configuration")
            private RaptorConfig raptor;

            @Schema(description = "GraphRAG knowledge graph configuration")
            @JsonProperty("graphrag")
            private GraphRagConfig graphRag;

            @Data
            @Builder
            @NoArgsConstructor
            @AllArgsConstructor
            @Schema(description = "RAPTOR (recursive summary index) configuration")
            @JsonIgnoreProperties(ignoreUnknown = true)
            public static class RaptorConfig implements Serializable {
                private static final long serialVersionUID = 1L;
                @Schema(description = "Whether to use the RAPTOR index")
                @JsonProperty("use_raptor")
                private Boolean useRaptor;
            }

            @Data
            @Builder
            @NoArgsConstructor
            @AllArgsConstructor
            @Schema(description = "GraphRAG (graph-enhanced retrieval) configuration")
            @JsonIgnoreProperties(ignoreUnknown = true)
            public static class GraphRagConfig implements Serializable {
                private static final long serialVersionUID = 1L;
                @Schema(description = "Whether to use the GraphRAG index")
                @JsonProperty("use_graphrag")
                private Boolean useGraphRag;
            }
        }
    }
}
