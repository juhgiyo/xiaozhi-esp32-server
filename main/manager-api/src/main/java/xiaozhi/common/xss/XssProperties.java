package xiaozhi.common.xss;

import java.util.Collections;
import java.util.List;

import org.springframework.boot.context.properties.ConfigurationProperties;

import lombok.Data;

/**
 * XSS settings
 * Website: https://www.renren.io
 */
@Data
@ConfigurationProperties(prefix = "renren.xss")
public class XssProperties {
    /**
     * Whether the XSS filter is on
     */
    private boolean enabled;
    /**
     * List of excluded URLs
     */
    private List<String> excludeUrls = Collections.emptyList();
}
