package xiaozhi.modules.config.service.impl;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.when;

import java.util.Map;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import cn.hutool.json.JSONObject;
import xiaozhi.common.redis.RedisUtils;
import xiaozhi.modules.agent.dao.AgentVoicePrintDao;
import xiaozhi.modules.agent.service.AgentContextProviderService;
import xiaozhi.modules.agent.service.AgentMcpAccessPointService;
import xiaozhi.modules.agent.service.AgentPluginMappingService;
import xiaozhi.modules.agent.service.AgentService;
import xiaozhi.modules.agent.service.AgentTemplateService;
import xiaozhi.modules.agent.vo.AgentInfoVO;
import xiaozhi.modules.correctword.service.CorrectWordFileService;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.service.DeviceService;
import xiaozhi.modules.model.entity.ModelConfigEntity;
import xiaozhi.modules.model.service.ModelConfigService;
import xiaozhi.modules.sys.service.SysParamsService;
import xiaozhi.modules.timbre.service.TimbreService;
import xiaozhi.modules.timbre.vo.TimbreDetailsVO;
import xiaozhi.modules.voiceclone.entity.VoiceCloneEntity;
import xiaozhi.modules.voiceclone.service.VoiceCloneService;

@ExtendWith(MockitoExtension.class)
class ConfigServiceImplTtsLanguageTest {

    private static final String MAC = "00:11:22:33:44:55";
    private static final String AGENT_ID = "agent-id";

    @Mock
    private SysParamsService sysParamsService;
    @Mock
    private DeviceService deviceService;
    @Mock
    private ModelConfigService modelConfigService;
    @Mock
    private AgentService agentService;
    @Mock
    private AgentTemplateService agentTemplateService;
    @Mock
    private RedisUtils redisUtils;
    @Mock
    private TimbreService timbreService;
    @Mock
    private AgentPluginMappingService agentPluginMappingService;
    @Mock
    private AgentMcpAccessPointService agentMcpAccessPointService;
    @Mock
    private AgentContextProviderService agentContextProviderService;
    @Mock
    private VoiceCloneService cloneVoiceService;
    @Mock
    private AgentVoicePrintDao agentVoicePrintDao;
    @Mock
    private CorrectWordFileService correctWordFileService;

    @InjectMocks
    private ConfigServiceImpl configService;

    private Object languageSentToTheServer(String agentLanguage) {
        AgentInfoVO agent = new AgentInfoVO();
        agent.setId(AGENT_ID);
        agent.setAgentName("agent");
        agent.setIntentModelId("Intent_nointent");
        agent.setTtsModelId("tts");
        agent.setTtsVoiceId("voice-id");
        agent.setTtsLanguage(agentLanguage);
        DeviceEntity device = new DeviceEntity();
        device.setAgentId(AGENT_ID);
        ModelConfigEntity tts = new ModelConfigEntity();
        tts.setId("tts");
        tts.setConfigJson(new JSONObject());
        when(redisUtils.get(anyString())).thenReturn(null);
        when(deviceService.getDeviceByMacAddress(MAC)).thenReturn(device);
        when(agentService.getAgentById(AGENT_ID)).thenReturn(agent);
        when(modelConfigService.getModelByIdFromCache("tts")).thenReturn(tts);

        Map<String, Object> result = configService.getAgentModels(MAC, Map.of());

        Map<?, ?> module = (Map<?, ?>) result.get("TTS");
        return ((Map<?, ?>) module.get("tts")).get("language");
    }

    @ParameterizedTest
    @CsvSource(delimiter = '|', value = {
            "English | English",
            "Mandarin, English | Mandarin",
            "普通话、英语 | 普通话",
    })
    void usesTheFirstLanguageOfTheVoice(String languages, String expected) {
        TimbreDetailsVO voice = new TimbreDetailsVO();
        voice.setLanguages(languages);
        when(timbreService.get("voice-id")).thenReturn(voice);

        assertEquals(expected, languageSentToTheServer(null));
    }

    @Test
    void theLanguageOfTheAgentComesFirst() {
        TimbreDetailsVO voice = new TimbreDetailsVO();
        voice.setLanguages("Mandarin, English");
        when(timbreService.get("voice-id")).thenReturn(voice);

        assertEquals("English", languageSentToTheServer("English"));
    }

    @Test
    void clonedVoicesWithoutALanguageUseEnglish() {
        when(cloneVoiceService.selectById("voice-id")).thenReturn(new VoiceCloneEntity());

        assertEquals("English", languageSentToTheServer(null));
    }
}
