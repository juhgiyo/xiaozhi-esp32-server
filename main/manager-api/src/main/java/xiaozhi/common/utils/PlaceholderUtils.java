package xiaozhi.common.utils;

import java.util.regex.Pattern;

/**
 * Detects settings that still contain example text
 */
public class PlaceholderUtils {

    private static final Pattern ENGLISH_PLACEHOLDER = Pattern.compile("(?<![A-Za-z0-9])your-");

    private PlaceholderUtils() {
    }

    /**
     * Returns true if the value is still example text, such as "your-api-key".
     * Existing configurations may contain the older Chinese placeholders ("你的api_key").
     */
    public static boolean isPlaceholder(String value) {
        return value != null && (value.contains("你") || ENGLISH_PLACEHOLDER.matcher(value).find());
    }
}
