package xiaozhi.modules.device.service.impl;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import xiaozhi.common.constant.Constant;
import xiaozhi.modules.sys.service.SysParamsService;

class DeviceTokenTest {
    private static final String MAC = "02:00:00:00:00:01";

    private SysParamsService params;
    private DeviceServiceImpl service;

    @BeforeEach
    void setUp() {
        params = Mockito.mock(SysParamsService.class);
        Mockito.when(params.getValue(Constant.SERVER_AUTH_ENABLED, true)).thenReturn("true");
        Mockito.when(params.getValue(Constant.SERVER_SECRET, false)).thenReturn("test-secret");
        service = new DeviceServiceImpl(null, null, params, null, null, null);
    }

    @Test
    void acceptsOnlyTheTokenOfThisDevice() throws Exception {
        String token = service.generateWebSocketToken("client", MAC);
        assertTrue(service.isDeviceTokenValid("Bearer " + token, "client", MAC));
        assertFalse(service.isDeviceTokenValid("Bearer " + token, "client", "02:00:00:00:00:02"));
        assertFalse(service.isDeviceTokenValid("Bearer " + token, "other", MAC));
    }

    @Test
    void refusesMissingBrokenAndOldTokens() throws Exception {
        String token = service.generateWebSocketToken("client", MAC);
        for (String bad : new String[] { null, "", "Bearer ", "Bearer x", "Bearer x.y", "Bearer x.1" }) {
            assertFalse(service.isDeviceTokenValid(bad, "client", MAC));
        }
        long old = Long.parseLong(token.split("\\.")[1]) - 31L * 24 * 60 * 60;
        assertFalse(service.isDeviceTokenValid("Bearer " + token.split("\\.")[0] + "." + old, "client", MAC));
    }

    @Test
    void needsNoTokenWhenAuthenticationIsOff() {
        Mockito.when(params.getValue(Constant.SERVER_AUTH_ENABLED, true)).thenReturn("false");
        assertTrue(service.isDeviceTokenValid(null, null, MAC));
    }
}
