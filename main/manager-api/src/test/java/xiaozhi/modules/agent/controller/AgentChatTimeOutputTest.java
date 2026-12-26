package xiaozhi.modules.agent.controller;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import xiaozhi.modules.agent.dto.AgentChatSessionDTO;
import xiaozhi.modules.security.config.WebMvcConfig;

@DisplayName("Format of the chat times in JSON")
class AgentChatTimeOutputTest {

    /** The real time is 2026-07-10T13:21:42Z, which is 21:21:42 in Beijing */
    private static final Instant INSTANT = Instant.parse("2026-07-10T13:21:42Z");
    private static final long EPOCH_MILLIS = INSTANT.toEpochMilli();
    private static final ZoneId DISPLAY_ZONE = ZoneId.of("Asia/Shanghai");

    @Test
    @DisplayName("Session DTO: the timestamp is serialized as a string, and the compatibility field keeps the old wall-clock text")
    void sessionPayloadKeepsBothFields() {
        AgentChatSessionDTO session = new AgentChatSessionDTO();
        session.setCreatedAtTimestamp(EPOCH_MILLIS);
        session.setCreatedAt(LocalDateTime.ofInstant(INSTANT, DISPLAY_ZONE));

        JsonNode payload = objectMapper().valueToTree(session);

        assertTrue(payload.path("createdAtTimestamp").isTextual(), "A Long timestamp must be serialized as a string");
        assertEquals(EPOCH_MILLIS, Long.parseLong(payload.path("createdAtTimestamp").asText()));
        assertEquals("2026-07-10 21:21:42", payload.path("createdAt").asText(),
                "The compatibility field must keep the old contract, otherwise the time changes for old clients");
    }

    @Test
    @DisplayName("Session DTO: if the time is missing, both fields are empty and do not become 1970")
    void sessionPayloadKeepsNulls() {
        JsonNode payload = objectMapper().valueToTree(new AgentChatSessionDTO());

        assertTrue(payload.path("createdAtTimestamp").isNull());
        assertTrue(payload.path("createdAt").isNull());
    }

    private ObjectMapper objectMapper() {
        return new WebMvcConfig().jackson2HttpMessageConverter().getObjectMapper();
    }
}
