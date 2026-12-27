package xiaozhi.common.utils;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.NullAndEmptySource;
import org.junit.jupiter.params.provider.ValueSource;

class PlaceholderUtilsTest {

    @ParameterizedTest
    @ValueSource(strings = { "your-api-key", "Bearer your-token", "你的api_key" })
    void detectsPlaceholders(String value) {
        assertTrue(PlaceholderUtils.isPlaceholder(value));
    }

    @ParameterizedTest
    @NullAndEmptySource
    @ValueSource(strings = { "ragflow-abc123", "sk-your_key", "notyour-key" })
    void acceptsOtherValues(String value) {
        assertFalse(PlaceholderUtils.isPlaceholder(value));
    }
}
