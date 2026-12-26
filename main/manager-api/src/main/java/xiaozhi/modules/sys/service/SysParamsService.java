package xiaozhi.modules.sys.service;

import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.sys.dto.SysParamsDTO;
import xiaozhi.modules.sys.entity.SysParamsEntity;

/**
 * Parameter management
 */
public interface SysParamsService extends BaseService<SysParamsEntity> {

    PageData<SysParamsDTO> page(Map<String, Object> params);

    List<SysParamsDTO> list(Map<String, Object> params);

    SysParamsDTO get(Long id);

    void save(SysParamsDTO dto);

    void update(SysParamsDTO dto);

    void delete(String[] ids);

    /**
     * Get the value of a parameter by its code
     *
     * @param paramCode Parameter code
     * @param fromCache Whether to read from the cache
     */
    String getValue(String paramCode, Boolean fromCache);

    /**
     * Get the value of a parameter as an object by its code
     *
     * @param paramCode Parameter code
     * @param clazz     The object
     */
    <T> T getValueObject(String paramCode, Class<T> clazz);

    /**
     * Update the value by parameter code
     *
     * @param paramCode  Parameter code
     * @param paramValue Parameter value
     */
    int updateValueByCode(String paramCode, String paramValue);

    /**
     * Initialize the server key
     */
    void initServerSecret();

    /**
     * Get the system feature menu settings
     *
     * @param fromCache Whether to read from the cache
     * @return JSON string with the system feature menu settings
     */
    String getSystemWebMenu(boolean fromCache);

    /**
     * Update the system feature menu settings (removes the plugins of turned off features automatically)
     *
     * @param configJson JSON with the new system feature menu settings
     */
    void updateSystemWebMenu(String configJson);
}
