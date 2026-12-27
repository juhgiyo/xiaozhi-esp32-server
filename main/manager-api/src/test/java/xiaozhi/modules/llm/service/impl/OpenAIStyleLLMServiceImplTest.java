package xiaozhi.modules.llm.service.impl;

import static org.hamcrest.Matchers.startsWith;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.jsonPath;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import java.util.List;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.http.MediaType;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestTemplate;

import cn.hutool.json.JSONObject;
import xiaozhi.modules.llm.service.LLMService;
import xiaozhi.modules.model.entity.ModelConfigEntity;
import xiaozhi.modules.model.service.ModelConfigService;

@DisplayName("Conversations are only sent to LLMs with a real API key")
class OpenAIStyleLLMServiceImplTest {
    private final ModelConfigService models = mock(ModelConfigService.class);
    private final OpenAIStyleLLMServiceImpl service = new OpenAIStyleLLMServiceImpl();
    private MockRestServiceServer server;

    @BeforeEach
    void setUp() {
        ReflectionTestUtils.setField(service, "modelConfigService", models);
        server = MockRestServiceServer
                .bindTo((RestTemplate) ReflectionTestUtils.getField(service, "restTemplate")).build();
        // The default LLM is not set up
        ModelConfigEntity defaultLlm = model("default", "https://default.example/v1", "your-api-key");
        defaultLlm.setIsDefault(1);
        when(models.getEnabledModelsByType("LLM")).thenReturn(List.of(defaultLlm));
    }

    private ModelConfigEntity model(String id, String baseUrl, String apiKey) {
        ModelConfigEntity model = new ModelConfigEntity();
        model.setId(id);
        model.setConfigJson(new JSONObject().set("type", "openai").set("model_name", "m")
                .set("base_url", baseUrl).set("api_key", apiKey));
        when(models.getModelByIdFromCache(id)).thenReturn(model);
        return model;
    }

    @ParameterizedTest
    @ValueSource(strings = { "your-api-key", "你的api_key", "" })
    void sendsNothingWithoutARealKey(String apiKey) {
        model("llm", "https://llm.example/v1", apiKey);

        // The mock server fails the test if it gets a request
        assertFalse(service.isAvailable("llm"));
        assertNull(service.generateTitle("Message 1: Hi", "llm"));
        assertTrue(LLMService.SUMMARY_FAILURES.contains(service.generateSummary("Message 1: Hi", null, "llm")));
        assertTrue(LLMService.SUMMARY_FAILURES
                .contains(service.generateSummaryWithHistory("Message 1: Hi", null, null, "llm")));
        assertNull(service.generateTitle("Message 1: Hi", null));
        server.verify();
    }

    @Test
    void worksWhenOnlyTheDefaultLlmIsNotSetUp() {
        model("llm", "https://llm.example/v1", "sk-real");
        server.expect(requestTo("https://llm.example/v1/chat/completions")).andRespond(withSuccess(
                "{\"choices\":[{\"message\":{\"content\":\"Greeting\"}}]}", MediaType.APPLICATION_JSON));

        assertEquals("Greeting", service.generateTitle("Message 1: Hi", "llm"));
        server.verify();
    }

    @ParameterizedTest
    @CsvSource({ "https://api.openai.com/v1,true", "https://eu.api.openai.com/v1/,true",
            "https://llm.example/v1,false", "https://api.openai.com.example/v1,false" })
    void usesTheParametersThatOpenAiAccepts(String baseUrl, boolean openAi) {
        model("llm", baseUrl, "sk-real");
        for (int i = 0; i < 3; i++) {
            server.expect(requestTo(startsWith(baseUrl)))
                    .andExpect(openAi ? jsonPath("$.max_tokens").doesNotExist() : jsonPath("$.max_tokens").exists())
                    .andExpect(openAi ? jsonPath("$.temperature").doesNotExist() : jsonPath("$.temperature").exists())
                    .andExpect(openAi ? jsonPath("$.max_completion_tokens").isNumber()
                            : jsonPath("$.max_completion_tokens").doesNotExist())
                    .andExpect(openAi ? jsonPath("$.store").value(false) : jsonPath("$.store").doesNotExist())
                    .andRespond(withSuccess("{\"choices\":[{\"message\":{\"content\":\"Text\"}}]}",
                            MediaType.APPLICATION_JSON));
        }

        assertEquals("Text", service.generateTitle("Message 1: Hi", "llm"));
        assertEquals("Text", service.generateSummary("Message 1: Hi", null, "llm"));
        assertEquals("Text", service.generateSummaryWithHistory("Message 1: Hi", null, null, "llm"));
        server.verify();
    }

    @Test
    void usesTheCompatibleAddressOfGemini() {
        ModelConfigEntity gemini = model("llm", null, "real-key");
        gemini.getConfigJson().set("type", "gemini");
        for (int i = 0; i < 3; i++) {
            server.expect(requestTo("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"))
                    .andExpect(jsonPath("$.max_tokens").value(org.hamcrest.Matchers.greaterThanOrEqualTo(1000)))
                    .andRespond(withSuccess("{\"choices\":[{\"message\":{\"content\":\"Text\"}}]}",
                            MediaType.APPLICATION_JSON));
        }

        assertEquals("Text", service.generateTitle("Message 1: Hi", "llm"));
        assertEquals("Text", service.generateSummary("Message 1: Hi", null, "llm"));
        assertEquals("Text", service.generateSummaryWithHistory("Message 1: Hi", null, null, "llm"));
        server.verify();
    }
}
