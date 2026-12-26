package xiaozhi.modules.agent.service.impl;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyBoolean;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.List;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.mockito.ArgumentCaptor;

import xiaozhi.modules.agent.dto.AgentChatHistoryDTO;
import xiaozhi.modules.agent.dto.AgentUpdateDTO;
import xiaozhi.modules.agent.entity.AgentChatHistoryEntity;
import xiaozhi.modules.agent.service.AgentChatHistoryService;
import xiaozhi.modules.agent.service.AgentChatTitleService;
import xiaozhi.modules.agent.service.AgentService;
import xiaozhi.modules.agent.vo.AgentInfoVO;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.service.DeviceService;
import xiaozhi.modules.llm.service.LLMService;
import xiaozhi.modules.model.service.ModelConfigService;

@DisplayName("Chat summary saved as the agent memory")
class AgentChatSummaryServiceImplTest {
    private static final String SESSION = "session";
    private static final String AGENT = "agent";

    private final AgentChatHistoryService history = mock(AgentChatHistoryService.class);
    private final AgentService agents = mock(AgentService.class);
    private final DeviceService devices = mock(DeviceService.class);
    private final LLMService llm = mock(LLMService.class);
    private final AgentInfoVO agent = new AgentInfoVO();
    private final AgentChatSummaryServiceImpl service = new AgentChatSummaryServiceImpl(history, agents,
            mock(AgentChatTitleService.class), devices, llm, mock(ModelConfigService.class));

    @BeforeEach
    void setUp() {
        AgentChatHistoryEntity row = new AgentChatHistoryEntity();
        row.setAgentId(AGENT);
        row.setMacAddress("00:11:22:33:44:55");
        when(history.getOne(any())).thenReturn(row);
        DeviceEntity device = new DeviceEntity();
        device.setAgentId(AGENT);
        when(devices.getDeviceByMacAddress(anyString())).thenReturn(device);
        agent.setMemModelId("Memory_mem_local_short");
        agent.setLlmModelId("LLM");
        when(agents.getAgentById(AGENT)).thenReturn(agent);
    }

    private void userSays(String... messages) {
        when(history.getChatHistoryBySessionId(AGENT, SESSION)).thenReturn(List.of(messages).stream().map(text -> {
            AgentChatHistoryDTO dto = new AgentChatHistoryDTO();
            dto.setChatType((byte) 1);
            dto.setContent(text);
            return dto;
        }).toList());
    }

    @ParameterizedTest
    @ValueSource(strings = { "LLM", "" })
    @DisplayName("A failure message of the LLM service is never saved as the memory")
    void failureMessagesAreNotSaved(String modelId) {
        agent.setLlmModelId(modelId);
        userSays("My sister lives in Lisbon");
        for (String failure : LLMService.SUMMARY_FAILURES) {
            when(llm.generateSummaryWithHistory(any(), any(), any(), any())).thenReturn(failure);
            service.generateAndSaveChatSummary(SESSION);
        }
        verify(agents, never()).updateAgentById(anyString(), any(AgentUpdateDTO.class), anyBoolean());
    }

    @Test
    @DisplayName("Weather, date, and device control questions are left out in English and Chinese")
    void unrelatedMessagesAreLeftOut() {
        userSays("What's the weather like?", "What time is it now?", "今天天气怎么样", "My sister lives in Lisbon",
                "I had a good time at the party");
        when(llm.generateSummaryWithHistory(any(), any(), any(), any())).thenReturn("summary");

        assertTrue(service.generateAndSaveChatSummary(SESSION));

        verify(llm).generateSummaryWithHistory(
                eq("Message 1: My sister lives in Lisbon\nMessage 2: I had a good time at the party\n"), any(), any(),
                contains("LLM"));
        ArgumentCaptor<AgentUpdateDTO> saved = ArgumentCaptor.forClass(AgentUpdateDTO.class);
        verify(agents).updateAgentById(eq(AGENT), saved.capture(), eq(false));
        assertEquals("summary", saved.getValue().getSummaryMemory());
    }

    @ParameterizedTest
    @CsvSource({ "SLM, true, SLM", "SLM, false, LLM", ", false, LLM", "'', false, LLM" })
    @DisplayName("Without a usable small model, the title comes from the main LLM of the agent")
    void titleModel(String slm, boolean usable, String expected) {
        agent.setSlmModelId(slm);
        when(llm.isAvailable("SLM")).thenReturn(usable);
        userSays("My sister lives in Lisbon");

        service.generateAndSaveChatTitle(SESSION);

        verify(llm).generateTitle(anyString(), eq(expected));
    }
}
