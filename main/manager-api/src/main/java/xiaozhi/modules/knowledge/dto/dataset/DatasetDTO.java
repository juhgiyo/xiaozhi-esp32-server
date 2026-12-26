package xiaozhi.modules.knowledge.dto.dataset;

import lombok.*;
import io.swagger.v3.oas.annotations.media.Schema;
import java.io.Serializable;
import java.util.List;
import java.util.Map;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonInclude;
import jakarta.validation.constraints.*;

/**
 * Combined DTO for knowledge base management
 * <p>
 * Container class with static inner classes for all request and response objects of the knowledge base module.
 * </p>
 */
@Schema(description = "Combined DTO for knowledge base management")
@JsonIgnoreProperties(ignoreUnknown = true)
public class DatasetDTO {

    // ========== Shared inner classes ==========

    /**
     * Parser configuration
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Parser configuration")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ParserConfig implements Serializable {

        @Schema(description = "Number of tokens per chunk", example = "128")
        @JsonProperty("chunk_token_num")
        private Integer chunkTokenNum;

        @Schema(description = "Delimiter", example = "\\n!?;。；！？")
        private String delimiter;

        @Schema(description = "Layout recognition model: DeepDOC / Simple", example = "DeepDOC")
        @JsonProperty("layout_recognize")
        private String layoutRecognize;

        @Schema(description = "Whether to convert Excel to HTML", example = "false")
        private Boolean html4excel;

        @Schema(description = "Number of keywords to generate automatically (0 turns it off)", example = "0")
        @JsonProperty("auto_keywords")
        private Integer autoKeywords;

        @Schema(description = "Number of questions to generate automatically (0 turns it off)", example = "0")
        @JsonProperty("auto_questions")
        private Integer autoQuestions;
    }

    // ========== Requests ==========

    /**
     * Request to create a knowledge base (endpoint 1: create)
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Request to create a knowledge base")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class CreateReq implements Serializable {

        @NotBlank(message = "The knowledge base name cannot be empty")
        @Schema(description = "Knowledge base name", requiredMode = Schema.RequiredMode.REQUIRED, example = "my_dataset")
        private String name;

        @Schema(description = "Knowledge base avatar (Base64)", example = "")
        private String avatar;

        @Schema(description = "Knowledge base description", example = "Stores the product documents")
        private String description;

        @Schema(description = "Embedding model name", example = "BAAI/bge-large-zh-v1.5")
        @JsonProperty("embedding_model")
        private String embeddingModel;

        @Schema(description = "Permission: me / team", example = "me")
        private String permission;

        @Schema(description = "Chunking method: naive / manual / qa / table / paper / book / laws / presentation / picture / one / knowledge_graph / email", example = "naive")
        @JsonProperty("chunk_method")
        private String chunkMethod;

        @Schema(description = "Parser configuration")
        @JsonProperty("parser_config")
        private ParserConfig parserConfig;
    }

    /**
     * Request to update a knowledge base (endpoint 4: update)
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Request to update a knowledge base")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class UpdateReq implements Serializable {

        @Schema(description = "Knowledge base name", example = "updated_dataset")
        private String name;

        @Schema(description = "Knowledge base avatar (Base64)", example = "")
        private String avatar;

        @Schema(description = "Knowledge base description", example = "The updated description")
        private String description;

        @Schema(description = "Permission: me / team", example = "team")
        private String permission;

        @Schema(description = "Embedding model name", example = "BAAI/bge-large-zh-v1.5")
        @JsonProperty("embedding_model")
        private String embeddingModel;

        @Schema(description = "Chunking method: naive / manual / qa / table / paper / book / laws / presentation / picture / one / knowledge_graph / email", example = "naive")
        @JsonProperty("chunk_method")
        private String chunkMethod;

        @Schema(description = "Parser configuration")
        @JsonProperty("parser_config")
        private ParserConfig parserConfig;

        @JsonInclude(JsonInclude.Include.NON_NULL)
        @Schema(description = "PageRank weight (0-100)", example = "50")
        private Integer pagerank;
    }

    /**
     * Request to list knowledge bases (endpoint 3: list_datasets)
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Request to list knowledge bases")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ListReq implements Serializable {

        @Schema(description = "Page number (starting at 1)", example = "1")
        private Integer page;

        @Schema(description = "Number of records per page", example = "30")
        @JsonProperty("page_size")
        private Integer pageSize;

        @Schema(description = "Sort field: create_time / update_time", example = "create_time")
        private String orderby;

        @Schema(description = "Whether to sort in descending order", example = "true")
        private Boolean desc;

        @Schema(description = "Filter by name (partial match)", example = "my_dataset")
        private String name;

        @Schema(description = "Filter by knowledge base ID", example = "abc123")
        private String id;
    }

    /**
     * Request to delete several knowledge bases (endpoint 2: delete)
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Request to delete several knowledge bases")
    public static class BatchIdReq implements Serializable {

        @NotNull(message = "The list of knowledge base IDs cannot be empty")
        @Size(min = 1, message = "At least one knowledge base ID is required")
        @Schema(description = "List of knowledge base IDs", requiredMode = Schema.RequiredMode.REQUIRED, example = "[\"id1\", \"id2\"]")
        private List<String> ids;
    }

    /**
     * Request to run GraphRAG
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Request to run GraphRAG")
    public static class RunGraphRagReq implements Serializable {

        @Schema(description = "List of entity types", example = "[\"person\", \"organization\"]")
        @JsonProperty("entity_types")
        private List<String> entityTypes;

        @Schema(description = "Build method: light / fast / full", example = "light")
        private String method;
    }

    /**
     * Request to run RAPTOR
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Request to run RAPTOR")
    public static class RunRaptorReq implements Serializable {

        @Schema(description = "Maximum number of clusters", example = "64")
        @JsonProperty("max_cluster")
        private Integer maxCluster;

        @Schema(description = "Custom prompt", example = "Summarize the following content...")
        private String prompt;
    }

    /**
     * Response VO with an async task ID (endpoints 7/8: run_graphrag/run_raptor)
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Response with an async task ID")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class TaskIdVO implements Serializable {

        @Schema(description = "GraphRAG task ID", example = "task_uuid_12345678")
        @JsonProperty("graphrag_task_id")
        private String graphragTaskId;

        @Schema(description = "RAPTOR task ID", example = "task_uuid_87654321")
        @JsonProperty("raptor_task_id")
        private String raptorTaskId;
    }

    // ========== Responses ==========

    /**
     * Knowledge base details VO (data item returned by endpoints 1/3)
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Knowledge base details VO")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class InfoVO implements Serializable {

        @Schema(description = "Knowledge base ID", example = "abc123")
        private String id;

        @Schema(description = "Knowledge base name", example = "my_dataset")
        private String name;

        @Schema(description = "Knowledge base avatar (Base64)", example = "")
        private String avatar;

        @Schema(description = "Tenant ID", example = "tenant_001")
        @JsonProperty("tenant_id")
        private String tenantId;

        @Schema(description = "Knowledge base description", example = "Stores the product documents")
        private String description;

        @Schema(description = "Embedding model name", example = "BAAI/bge-large-zh-v1.5")
        @JsonProperty("embedding_model")
        private String embeddingModel;

        @Schema(description = "Permission: me / team", example = "me")
        private String permission;

        @Schema(description = "Chunking method", example = "naive")
        @JsonProperty("chunk_method")
        private String chunkMethod;

        @Schema(description = "Parser configuration")
        @JsonProperty("parser_config")
        private ParserConfig parserConfig;

        @Schema(description = "Total number of chunks", example = "1024")
        @JsonProperty("chunk_count")
        private Long chunkCount;

        @Schema(description = "Total number of documents", example = "50")
        @JsonProperty("document_count")
        private Long documentCount;

        @Schema(description = "Creation time (timestamp)", example = "1700000000000")
        @JsonProperty("create_time")
        private Long createTime;

        @Schema(description = "Update time (timestamp)", example = "1700000001000")
        @JsonProperty("update_time")
        private Long updateTime;

        @Schema(description = "Total number of tokens", example = "102400")
        @JsonProperty("token_num")
        private Long tokenNum;

        @Schema(description = "Creation date (format: yyyy-MM-dd HH:mm:ss)")
        @JsonProperty("create_date")
        private String createDate;

        @Schema(description = "Last update date (format: yyyy-MM-dd HH:mm:ss)")
        @JsonProperty("update_date")
        private String updateDate;
    }

    /**
     * Response VO for batch operations
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Response VO for batch operations")
    public static class BatchOperationVO implements Serializable {

        @Schema(description = "Number of successful operations", example = "5")
        @JsonProperty("success_count")
        private Integer successCount;

        @Schema(description = "List of errors")
        private List<Object> errors;
    }

    // ========== Knowledge graph ==========

    /**
     * Knowledge graph data VO (endpoint 5: knowledge_graph)
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Knowledge graph data VO")
    public static class GraphVO implements Serializable {

        @Schema(description = "List of graph nodes")
        private List<Node> nodes;

        @Schema(description = "List of graph edges")
        private List<Edge> edges;

        @Schema(description = "Mind map data")
        @JsonProperty("mind_map")
        private Map<String, Object> mindMap;

        /**
         * Graph node
         */
        @Data
        @NoArgsConstructor
        @AllArgsConstructor
        @Builder
        @Schema(description = "Graph node")
        @JsonIgnoreProperties(ignoreUnknown = true)
        public static class Node implements Serializable {

            @Schema(description = "Node ID", example = "node_001")
            private String id;

            @Schema(description = "Node label", example = "Product")
            private String label;

            @Schema(description = "PageRank value", example = "0.85")
            private Double pagerank;

            @Schema(description = "Node color", example = "#FF5733")
            private String color;

            @Schema(description = "URL of the node image", example = "https://example.com/icon.png")
            private String img;
        }

        /**
         * Graph edge
         */
        @Data
        @NoArgsConstructor
        @AllArgsConstructor
        @Builder
        @Schema(description = "Graph edge")
        @JsonIgnoreProperties(ignoreUnknown = true)
        public static class Edge implements Serializable {

            @Schema(description = "Source node ID", example = "node_001")
            private String source;

            @Schema(description = "Target node ID", example = "node_002")
            private String target;

            @Schema(description = "Edge weight", example = "0.75")
            private Double weight;

            @Schema(description = "Edge label (describes the relation)", example = "belongs to")
            private String label;
        }
    }

    // ========== Tracking of async tasks (GraphRAG/RAPTOR) ==========

    /**
     * Async task tracking VO (endpoints 9/10: task progress)
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    @Schema(description = "Async task tracking VO")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class TaskTraceVO implements Serializable {

        @Schema(description = "Task ID", example = "task_001")
        private String id;

        @Schema(description = "Document ID", example = "doc_001")
        @JsonProperty("doc_id")
        private String docId;

        @Schema(description = "First page number", example = "1")
        @JsonProperty("from_page")
        private Integer fromPage;

        @Schema(description = "Last page number", example = "10")
        @JsonProperty("to_page")
        private Integer toPage;

        @Schema(description = "Progress (0.0 - 1.0)", example = "0.75")
        private Double progress;

        @Schema(description = "Progress message", example = "Processing page 5...")
        @JsonProperty("progress_msg")
        private String progressMsg;

        @Schema(description = "Creation time (timestamp)", example = "1700000000000")
        @JsonProperty("create_time")
        private Long createTime;

        @Schema(description = "Update time (timestamp)", example = "1700000001000")
        @JsonProperty("update_time")
        private Long updateTime;
    }
}
