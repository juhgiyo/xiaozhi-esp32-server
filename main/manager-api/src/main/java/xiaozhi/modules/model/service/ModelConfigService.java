package xiaozhi.modules.model.service;

import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.model.dto.LlmModelBasicInfoDTO;
import xiaozhi.modules.model.dto.ModelBasicInfoDTO;
import xiaozhi.modules.model.dto.ModelConfigBodyDTO;
import xiaozhi.modules.model.dto.ModelConfigDTO;
import xiaozhi.modules.model.entity.ModelConfigEntity;

public interface ModelConfigService extends BaseService<ModelConfigEntity> {

    List<ModelBasicInfoDTO> getModelCodeList(String modelType, String modelName);

    List<LlmModelBasicInfoDTO> getLlmModelCodeList(String modelName);

    PageData<ModelConfigDTO> getPageList(String modelType, String modelName, String page, String limit);

    ModelConfigDTO add(String modelType, String provideCode, ModelConfigBodyDTO modelConfigBodyDTO);

    ModelConfigDTO edit(String modelType, String provideCode, String id, ModelConfigBodyDTO modelConfigBodyDTO);

    void delete(String id);

    /**
     * Get a model name by ID
     * 
     * @param id Model ID
     * @return Model name
     */
    String getModelNameById(String id);

    /**
     * Get a model configuration by ID
     * 
     * @param id Model ID
     * @return Model configuration entity
     */
    ModelConfigEntity getModelByIdFromCache(String id);

    /**
     * Set the default model
     *
     * @param modelType Model type
     * @param isDefault Whether this is the default (1: yes, 0: no)
     */
    void setDefaultModel(String modelType, int isDefault);

    /**
     * Get the matching TTS platforms
     *
     * @return List of TTS platforms (id and modelName)
     */
    List<Map<String, Object>> getTtsPlatformList();

    /**
     * Get all enabled model configurations of a model type
     *
     * @param modelType Model type (such as LLM, TTS, or ASR)
     * @return List of enabled model configurations
     */
    List<ModelConfigEntity> getEnabledModelsByType(String modelType);
}
