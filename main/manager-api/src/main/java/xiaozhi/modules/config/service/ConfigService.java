package xiaozhi.modules.config.service;

import java.util.List;
import java.util.Map;

public interface ConfigService {
    /**
     * Get the server configuration
     *
     * @param isCache Whether to cache
     * @return Configuration
     */
    Map<String, Object> getConfig(Boolean isCache);

    /**
     * Get the model configuration of an agent
     *
     * @param macAddress     MAC address
     * @param selectedModule Models already loaded by the client
     * @return Model configuration
     */
    Map<String, Object> getAgentModels(String macAddress, Map<String, String> selectedModule);

    /**
     * Get the replacement words of an agent
     *
     * @param macAddress MAC address of the device
     * @return List of replacement words, such as ["template1|template01", "template2|template02"]
     */
    List<String> getCorrectWords(String macAddress);
}
