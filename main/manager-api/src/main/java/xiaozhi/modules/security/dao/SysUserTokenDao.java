package xiaozhi.modules.security.dao;

import java.util.Date;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import xiaozhi.common.dao.BaseDao;
import xiaozhi.modules.security.entity.SysUserTokenEntity;

/**
 * System user token
 * Copyright (c) Renren Open Source All rights reserved.
 * Website: https://www.renren.io
 */
@Mapper
public interface SysUserTokenDao extends BaseDao<SysUserTokenEntity> {

    SysUserTokenEntity getByToken(String token);

    SysUserTokenEntity getByUserId(Long userId);

    void logout(@Param("userId") Long userId, @Param("expireDate") Date expireDate);

    /**
     * CAS update that exchanges the old token for a new one. It only overwrites the token if the old one has not
     * expired and belongs to the given user.
     * Returns the number of affected rows (0 means that the condition did not match, because the token was already
     * refreshed by another request or has expired).
     */
    int refreshTokenCAS(@Param("userId") Long userId,
            @Param("oldToken") String oldToken,
            @Param("newToken") String newToken,
            @Param("newExpire") Date newExpire,
            @Param("updateDate") Date updateDate);
}
