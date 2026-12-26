package xiaozhi.modules.knowledge.dto.document;

import lombok.*;
import io.swagger.v3.oas.annotations.media.Schema;
import java.io.Serializable;
import java.util.List;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import jakarta.validation.constraints.*;

/**
 * Combined DTO for chunk management
 */
@Schema(description = "Combined DTO for chunk management")
@JsonIgnoreProperties(ignoreUnknown = true)
public class ChunkDTO {

    /**
     * Parameters for adding a chunk
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Parameters for adding a chunk")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class AddReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Chunk content", requiredMode = Schema.RequiredMode.REQUIRED)
        @NotBlank(message = "The chunk content cannot be empty")
        private String content;

        @Schema(description = "List of important keywords")
        @JsonProperty("important_keywords")
        private List<String> importantKeywords;

        @Schema(description = "List of preset questions")
        private List<String> questions;
    }

    /**
     * Parameters for updating a chunk
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Parameters for updating a chunk")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class UpdateReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "New chunk content")
        private String content;

        @Schema(description = "New list of keywords (replaces the existing list)")
        @JsonProperty("important_keywords")
        private List<String> importantKeywords;

        @Schema(description = "Enable or disable (true: enable, false: disable)")
        private Boolean available;
    }

    /**
     * Parameters for listing chunks
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Parameters for listing chunks")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ListReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Page number (default 1)")
        private Integer page;

        @Schema(description = "Number of records per page (default 30)")
        @JsonProperty("page_size")
        private Integer pageSize;

        @Schema(description = "Search keyword (full-text search)")
        private String keywords;

        @Schema(description = "Exact chunk ID")
        private String id;
    }

    /**
     * Parameters for deleting several chunks
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Parameters for deleting several chunks")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class RemoveReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "List of chunk IDs", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("chunk_ids")
        @NotEmpty(message = "The list of chunk IDs cannot be empty")
        private List<String> chunkIds;
    }

    /**
     * Document chunk VO
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Document chunk")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class InfoVO implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Chunk ID (usually document_id + index)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String id;

        @Schema(description = "Text of the chunk (main target of the full-text search)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String content;

        @Schema(description = "ID of the document it belongs to", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("document_id")
        private String documentId;

        @Schema(description = "Document name / keyword")
        @JsonProperty("docnm_kwd")
        private String docnmKwd;

        @Schema(description = "List of important keywords (improves keyword search)")
        @JsonProperty("important_keywords")
        private List<String> importantKeywords;

        @Schema(description = "List of preset questions (improves Q&A mode)")
        private List<String> questions;

        @Schema(description = "ID of the related image")
        @JsonProperty("image_id")
        private String imageId;

        @Schema(description = "ID of the knowledge base it belongs to")
        @JsonProperty("dataset_id")
        private String datasetId;

        @Schema(description = "Whether the chunk is available (true: included in searches, false: disabled)")
        private Boolean available;

        @Schema(description = "Positions of the chunk in the original text (RAGFlow returns a nested array, such as [[start, end, filename]])")
        private List<List<Object>> positions;

        @Schema(description = "List of token IDs")
        @JsonProperty("token")
        private List<Integer> token;
    }

    /**
     * Combined response with a list of chunks
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Combined response with a list of chunks")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ListVO implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "List of chunks")
        private List<InfoVO> chunks;

        @Schema(description = "Details of the related document")
        private DocumentDTO.InfoVO doc;

        @Schema(description = "Total number of records")
        private Long total;
    }
}
