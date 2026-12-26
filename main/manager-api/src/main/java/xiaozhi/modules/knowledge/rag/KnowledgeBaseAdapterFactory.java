package xiaozhi.modules.knowledge.rag;

import java.util.HashMap;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

import lombok.extern.slf4j.Slf4j;
import xiaozhi.common.exception.ErrorCode;
import xiaozhi.common.exception.RenException;

/**
 * Factory of the knowledge base adapters
 * Creates and manages the different types of knowledge base API adapters
 */
@Slf4j
public class KnowledgeBaseAdapterFactory {

    // Mapping of the registered adapter types
    private static final Map<String, Class<? extends KnowledgeBaseAdapter>> adapterRegistry = new HashMap<>();

    // Cache of the adapter instances
    private static final Map<String, KnowledgeBaseAdapter> adapterCache = new ConcurrentHashMap<>();

    // Maximum number of cached instances, to prevent a memory leak (Issue 9)
    private static final int MAX_CACHE_SIZE = 50;

    static {
        // Register the built-in adapter types
        registerAdapter("ragflow", xiaozhi.modules.knowledge.rag.impl.RAGFlowAdapter.class);
        // More adapter types can be registered here
    }

    /**
     * Register a new adapter type
     * 
     * @param adapterType  Adapter type identifier
     * @param adapterClass Adapter class
     */
    public static void registerAdapter(String adapterType, Class<? extends KnowledgeBaseAdapter> adapterClass) {
        if (adapterRegistry.containsKey(adapterType)) {
            log.warn("The adapter type '{}' already exists and will be replaced", adapterType);
        }
        adapterRegistry.put(adapterType, adapterClass);
        log.info("Registered adapter type: {} -> {}", adapterType, adapterClass.getSimpleName());
    }

    /**
     * Get an adapter instance
     * 
     * @param adapterType Adapter type
     * @param config      Configuration parameters
     * @return Adapter instance
     */
    public static KnowledgeBaseAdapter getAdapter(String adapterType, Map<String, Object> config) {
        String cacheKey = buildCacheKey(adapterType, config);

        // Check whether the instance is already in the cache
        if (adapterCache.containsKey(cacheKey)) {
            log.debug("Got the adapter instance from the cache: {}", cacheKey);
            return adapterCache.get(cacheKey);
        }

        // Create a new adapter instance
        KnowledgeBaseAdapter adapter = createAdapter(adapterType, config);

        // Cache the adapter instance (with a check of the limit)
        if (adapterCache.size() >= MAX_CACHE_SIZE) {
            log.warn("The adapter cache has reached its limit ({}), clearing it to protect the memory", MAX_CACHE_SIZE);
            // Simple approach: clear everything. LRU is a better choice for production
            adapterCache.clear();
        }

        adapterCache.put(cacheKey, adapter);
        log.info("Created and cached the adapter instance: {}", cacheKey);

        return adapter;
    }

    /**
     * Get an adapter instance (without a configuration)
     * 
     * @param adapterType Adapter type
     * @return Adapter instance
     */
    public static KnowledgeBaseAdapter getAdapter(String adapterType) {
        return getAdapter(adapterType, null);
    }

    /**
     * Get all registered adapter types
     * 
     * @return Set of adapter types
     */
    public static Set<String> getRegisteredAdapterTypes() {
        return adapterRegistry.keySet();
    }

    /**
     * Check whether an adapter type is registered
     * 
     * @param adapterType Adapter type
     * @return Whether it is registered
     */
    public static boolean isAdapterTypeRegistered(String adapterType) {
        return adapterRegistry.containsKey(adapterType);
    }

    /**
     * Clear the adapter cache
     */
    public static void clearCache() {
        int cacheSize = adapterCache.size();
        adapterCache.clear();
        log.info("Clearing the adapter cache, removed {} instances in total", cacheSize);
    }

    /**
     * Remove the cache of one adapter type
     * 
     * @param adapterType Adapter type
     */
    public static void removeCacheByType(String adapterType) {
        int removedCount = 0;
        for (String cacheKey : adapterCache.keySet()) {
            if (cacheKey.startsWith(adapterType + "@")) {
                adapterCache.remove(cacheKey);
                removedCount++;
            }
        }
        log.info("Removed the cache of the adapter type '{}', {} instances in total", adapterType, removedCount);
    }

    /**
     * Get the status of the adapter factory
     * 
     * @return Status information
     */
    public static Map<String, Object> getFactoryStatus() {
        Map<String, Object> status = new HashMap<>();
        status.put("registeredAdapterTypes", adapterRegistry.keySet());
        status.put("cachedAdapterCount", adapterCache.size());
        status.put("cacheKeys", adapterCache.keySet());
        return status;
    }

    /**
     * Create an adapter instance
     * 
     * @param adapterType Adapter type
     * @param config      Configuration parameters
     * @return Adapter instance
     */
    private static KnowledgeBaseAdapter createAdapter(String adapterType, Map<String, Object> config) {
        if (!adapterRegistry.containsKey(adapterType)) {
            throw new RenException(ErrorCode.RAG_ADAPTER_TYPE_NOT_SUPPORTED,
                    "Unsupported adapter type: " + adapterType);
        }

        try {
            Class<? extends KnowledgeBaseAdapter> adapterClass = adapterRegistry.get(adapterType);
            KnowledgeBaseAdapter adapter = adapterClass.getDeclaredConstructor().newInstance();

            // Initialize the adapter
            if (config != null) {
                adapter.initialize(config);

                // Validate the configuration
                if (!adapter.validateConfig(config)) {
                    throw new RenException(ErrorCode.RAG_CONFIG_VALIDATION_FAILED,
                            "Failed to validate the adapter configuration: " + adapterType);
                }
            }

            log.info("Created the adapter instance: {}", adapterType);
            return adapter;

        } catch (Exception e) {
            log.error("Failed to create the adapter instance: {}", adapterType, e);
            throw new RenException(ErrorCode.RAG_ADAPTER_CREATION_FAILED,
                    "Failed to create the adapter: " + adapterType + ", error: " + e.getMessage());
        }
    }

    /**
     * Build the cache key
     * 
     * @param adapterType Adapter type
     * @param config      Configuration parameters
     * @return Cache key
     */
    private static String buildCacheKey(String adapterType, Map<String, Object> config) {
        if (config == null || config.isEmpty()) {
            return adapterType + "@default";
        }

        // Generate the cache key from the configuration parameters
        StringBuilder keyBuilder = new StringBuilder(adapterType + "@");

        // Use the hash of the configuration as part of the cache key
        int configHash = config.hashCode();
        keyBuilder.append(configHash);

        return keyBuilder.toString();
    }
}