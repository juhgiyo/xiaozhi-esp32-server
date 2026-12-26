package xiaozhi.modules.knowledge.rag.impl;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class RAGFlowAdapterTest {

    @ParameterizedTest
    @ValueSource(strings = { "your-api-key", "Bearer your-token", "你的api_key" })
    void detectsPlaceholders(String value) {
        assertTrue(RAGFlowAdapter.isPlaceholder(value));
    }

    @ParameterizedTest
    @ValueSource(strings = { "ragflow-abc123", "sk-your_key", "notyour-key" })
    void acceptsRealValues(String value) {
        assertFalse(RAGFlowAdapter.isPlaceholder(value));
    }
}
