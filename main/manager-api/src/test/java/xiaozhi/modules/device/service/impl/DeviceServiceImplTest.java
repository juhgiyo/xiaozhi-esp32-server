package xiaozhi.modules.device.service.impl;

import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.mockStatic;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.List;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.mockito.MockedStatic;

import com.baomidou.mybatisplus.core.conditions.update.UpdateWrapper;

import xiaozhi.common.redis.RedisUtils;
import xiaozhi.common.user.UserDetail;
import xiaozhi.modules.device.dao.DeviceDao;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.service.DeviceAddressBookService;
import xiaozhi.modules.device.service.OtaService;
import xiaozhi.modules.security.user.SecurityUser;
import xiaozhi.modules.sys.service.SysParamsService;
import xiaozhi.modules.sys.service.SysUserUtilService;

@DisplayName("Regression tests of the device owner check")
class DeviceServiceImplTest {

    private static final String MAC = "00:11:22:33:44:55";
    private static final long USER_ID = 1L;
    private static final long OTHER_USER_ID = 2L;

    @Test
    @DisplayName("Returns the device if it belongs to the current user")
    void deviceOwnedByCurrentUserIsReturned() {
        DeviceEntity device = device(USER_ID);
        DeviceServiceImpl service = serviceWithDeviceDao(daoReturning(device));

        try (MockedStatic<SecurityUser> securityUser = mockStatic(SecurityUser.class)) {
            securityUser.when(SecurityUser::getUser).thenReturn(user(USER_ID));

            assertSame(device, service.getOwnedDeviceByMacAddress(MAC));
        }
    }

    @Test
    @DisplayName("A device of someone else counts as not found")
    void deviceOwnedByAnotherUserIsHidden() {
        DeviceServiceImpl service = serviceWithDeviceDao(daoReturning(device(OTHER_USER_ID)));

        try (MockedStatic<SecurityUser> securityUser = mockStatic(SecurityUser.class)) {
            securityUser.when(SecurityUser::getUser).thenReturn(user(USER_ID));

            assertNull(service.getOwnedDeviceByMacAddress(MAC));
        }
    }

    @Test
    @DisplayName("A device that is not registered counts as not found")
    void unregisteredDeviceIsHidden() {
        DeviceServiceImpl service = serviceWithDeviceDao(daoReturning(List.of()));

        try (MockedStatic<SecurityUser> securityUser = mockStatic(SecurityUser.class)) {
            securityUser.when(SecurityUser::getUser).thenReturn(user(USER_ID));

            assertNull(service.getOwnedDeviceByMacAddress(MAC));
        }
    }

    @Test
    @DisplayName("A device without an owner counts as not found")
    void unboundDeviceIsHidden() {
        DeviceServiceImpl service = serviceWithDeviceDao(daoReturning(device(null)));

        try (MockedStatic<SecurityUser> securityUser = mockStatic(SecurityUser.class)) {
            securityUser.when(SecurityUser::getUser).thenReturn(user(USER_ID));

            assertNull(service.getOwnedDeviceByMacAddress(MAC));
        }
    }

    @Test
    @DisplayName("Without a logged-in user, the device counts as not found")
    void anonymousCallerGetsNothing() {
        DeviceServiceImpl service = serviceWithDeviceDao(daoReturning(device(USER_ID)));

        // What an anonymous call really looks like: getUser() returns an empty object with an empty id, not null
        try (MockedStatic<SecurityUser> securityUser = mockStatic(SecurityUser.class)) {
            securityUser.when(SecurityUser::getUser).thenReturn(new UserDetail());

            assertNull(service.getOwnedDeviceByMacAddress(MAC));
        }
    }

    @Test
    @DisplayName("If the database has two rows for the same MAC address that differ only in case, the owner check uses the first one and no longer throws an exception")
    void duplicateMacDifferingOnlyInCaseStillReturnsTheDevice() {
        DeviceEntity first = device(USER_ID, "device-1");
        DeviceEntity second = device(USER_ID, "device-2");
        DeviceServiceImpl service = serviceWithDeviceDao(daoReturning(List.of(first, second)));

        try (MockedStatic<SecurityUser> securityUser = mockStatic(SecurityUser.class)) {
            securityUser.when(SecurityUser::getUser).thenReturn(user(USER_ID));

            assertSame(first, service.getOwnedDeviceByMacAddress(MAC));
        }
    }

    @Test
    @DisplayName("Unbinding one's own device also clears its address book")
    void unbindOwnDeviceClearsItsAddressBook() {
        DeviceDao dao = mock(DeviceDao.class);
        when(dao.selectById("device-1")).thenReturn(device(USER_ID, "device-1"));
        DeviceAddressBookService addressBookService = mock(DeviceAddressBookService.class);
        DeviceServiceImpl service = serviceWithDao(dao, addressBookService);

        service.unbindDevice(USER_ID, "device-1");

        verify(dao).delete(any(UpdateWrapper.class));
        verify(addressBookService).deleteByMacAddresses(List.of(MAC));
    }

    @Test
    @DisplayName("Unbinding someone else's device deletes nothing, including the address book")
    void unbindAnotherUsersDeviceDeletesNothing() {
        DeviceDao dao = mock(DeviceDao.class);
        when(dao.selectById("device-1")).thenReturn(device(OTHER_USER_ID, "device-1"));
        DeviceAddressBookService addressBookService = mock(DeviceAddressBookService.class);
        DeviceServiceImpl service = serviceWithDao(dao, addressBookService);

        service.unbindDevice(USER_ID, "device-1");

        verify(dao, never()).delete(any(UpdateWrapper.class));
        verify(addressBookService, never()).deleteByMacAddresses(anyList());
    }

    private DeviceServiceImpl serviceWithDao(DeviceDao dao, DeviceAddressBookService addressBookService) {
        // baseDao belongs to the parent class, and the subclass assigns it to this. The test class cannot reach it
        // itself
        return new DeviceServiceImpl(
                dao, mock(SysUserUtilService.class), mock(SysParamsService.class),
                mock(RedisUtils.class), mock(OtaService.class), addressBookService) {
            {
                this.baseDao = dao;
            }
        };
    }

    private DeviceServiceImpl serviceWithDeviceDao(DeviceDao dao) {
        return serviceWithDao(dao, mock(DeviceAddressBookService.class));
    }

    private DeviceDao daoReturning(DeviceEntity device) {
        return daoReturning(List.of(device));
    }

    private DeviceDao daoReturning(List<DeviceEntity> rows) {
        DeviceDao dao = mock(DeviceDao.class);
        when(dao.selectList(any())).thenReturn(rows);
        return dao;
    }

    private DeviceEntity device(Long userId) {
        return device(userId, null);
    }

    private DeviceEntity device(Long userId, String id) {
        DeviceEntity entity = new DeviceEntity();
        entity.setId(id);
        entity.setMacAddress(MAC);
        entity.setUserId(userId);
        return entity;
    }

    private UserDetail user(long id) {
        UserDetail user = new UserDetail();
        user.setId(id);
        return user;
    }
}
