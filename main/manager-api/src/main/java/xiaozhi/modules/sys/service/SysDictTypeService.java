package xiaozhi.modules.sys.service;

import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.sys.dto.SysDictTypeDTO;
import xiaozhi.modules.sys.entity.SysDictTypeEntity;
import xiaozhi.modules.sys.vo.SysDictTypeVO;

/**
 * Data dictionary
 */
public interface SysDictTypeService extends BaseService<SysDictTypeEntity> {

    /**
     * Get a page of dictionary types
     *
     * @param params Query parameters, with the page and the conditions
     * @return Page of dictionary types
     */
    PageData<SysDictTypeVO> page(Map<String, Object> params);

    /**
     * Get a dictionary type by ID
     *
     * @param id Dictionary type ID
     * @return Dictionary type object
     */
    SysDictTypeVO get(Long id);

    /**
     * Save a dictionary type
     *
     * @param dto Dictionary type data transfer object
     */
    void save(SysDictTypeDTO dto);

    /**
     * Update a dictionary type
     *
     * @param dto Dictionary type data transfer object
     */
    void update(SysDictTypeDTO dto);

    /**
     * Delete dictionary types
     *
     * @param ids Array of the dictionary type IDs to delete
     */
    void delete(Long[] ids);

    /**
     * List all dictionary types
     *
     * @return List of dictionary types
     */
    List<SysDictTypeVO> list(Map<String, Object> params);
}