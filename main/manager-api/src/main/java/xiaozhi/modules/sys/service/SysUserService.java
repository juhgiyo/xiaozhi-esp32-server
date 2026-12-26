package xiaozhi.modules.sys.service;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.sys.dto.AdminPageUserDTO;
import xiaozhi.modules.sys.dto.PasswordDTO;
import xiaozhi.modules.sys.dto.SysUserDTO;
import xiaozhi.modules.sys.entity.SysUserEntity;
import xiaozhi.modules.sys.vo.AdminPageUserVO;

/**
 * System user
 */
public interface SysUserService extends BaseService<SysUserEntity> {

    SysUserDTO getByUsername(String username);

    SysUserDTO getByUserId(Long userId);

    void save(SysUserDTO dto);

    /**
     * Delete the given user with their devices and agents
     * 
     * @param ids
     */
    void deleteById(Long ids);

    /**
     * Check whether the password may be changed
     * 
     * @param userId      User ID
     * @param passwordDTO Parameters for checking the password
     */
    void changePassword(Long userId, PasswordDTO passwordDTO);

    /**
     * Change the password directly, without a check
     * 
     * @param userId   User ID
     * @param password Password
     */
    void changePasswordDirectly(Long userId, String password);

    /**
     * Reset the password
     * 
     * @param userId User ID
     * @return Generate a random password that follows the rules
     */
    String resetPassword(Long userId);

    /**
     * Page of users for the administrator
     * 
     * @param dto Parameters of the paged query
     * @return Page of the list
     */
    PageData<AdminPageUserVO> page(AdminPageUserDTO dto);

    /**
     * Change the status of several users
     * 
     * @param status  User status
     * @param userIds Array of user IDs
     */
    void changeStatus(Integer status, String[] userIds);

    /**
     * Whether users can register
     * 
     * @return Whether users can register
     */
    boolean getAllowUserRegister();
}
