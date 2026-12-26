package xiaozhi.common.service;

import java.io.Serializable;
import java.util.Collection;

import com.baomidou.mybatisplus.core.conditions.Wrapper;

/**
 * Base service interface that all services must extend
 * Website: https://www.renren.io
 */
public interface BaseService<T> {
    Class<T> currentModelClass();

    /**
     * <p>
     * Insert a record (selected fields, by strategy)
     * </p>
     *
     * @param entity Entity
     */
    boolean insert(T entity);

    /**
     * <p>
     * Insert in batches. Oracle and SQL Server are not supported
     * </p>
     *
     * @param entityList Collection of entities
     */
    boolean insertBatch(Collection<T> entityList);

    /**
     * <p>
     * Insert in batches. Oracle and SQL Server are not supported
     * </p>
     *
     * @param entityList Collection of entities
     * @param batchSize  Batch size for inserts
     */
    boolean insertBatch(Collection<T> entityList, int batchSize);

    /**
     * <p>
     * Update the selected fields by ID
     * </p>
     *
     * @param entity Entity
     */
    boolean updateById(T entity);

    /**
     * <p>
     * Update records that match the whereEntity condition
     * </p>
     *
     * @param entity        Entity
     * @param updateWrapper Wrapper class for the entity operation
     *                      {@link com.baomidou.mybatisplus.core.conditions.update.UpdateWrapper}
     */
    boolean update(T entity, Wrapper<T> updateWrapper);

    /**
     * <p>
     * Update in batches by ID
     * </p>
     *
     * @param entityList Collection of entities
     */
    boolean updateBatchById(Collection<T> entityList);

    /**
     * <p>
     * Update in batches by ID
     * </p>
     *
     * @param entityList Collection of entities
     * @param batchSize  Batch size for updates
     */
    boolean updateBatchById(Collection<T> entityList, int batchSize);

    /**
     * <p>
     * Find by ID
     * </p>
     *
     * @param id Primary key ID
     */
    T selectById(Serializable id);

    /**
     * <p>
     * Delete by ID
     * </p>
     *
     * @param id Primary key ID
     */
    boolean deleteById(Serializable id);

    /**
     * <p>
     * Delete in batches by ID
     * </p>
     *
     * @param idList List of primary key IDs
     */
    boolean deleteBatchIds(Collection<? extends Serializable> idList);
}