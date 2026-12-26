package xiaozhi.modules.agent.service.impl;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;

import org.apache.ibatis.executor.Executor;
import org.apache.ibatis.mapping.BoundSql;
import org.apache.ibatis.mapping.MappedStatement;
import org.apache.ibatis.session.ResultHandler;
import org.apache.ibatis.session.RowBounds;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import com.baomidou.mybatisplus.extension.plugins.MybatisPlusInterceptor;
import com.baomidou.mybatisplus.extension.plugins.inner.InnerInterceptor;

import xiaozhi.common.constant.Constant;
import xiaozhi.common.page.PageData;
import xiaozhi.modules.agent.dto.AgentChatHistoryDTO;
import xiaozhi.modules.agent.dto.AgentChatSessionDTO;
import xiaozhi.modules.agent.service.AgentChatHistoryService;
import xiaozhi.testsupport.IntegrationTestEnvironment;

/**
 * End-to-end regression test for the chat timestamps. Connects to a real MySQL with the connection time zone fixed
 * to Asia/Shanghai.
 * If the code read the time with {@code LocalDateTime.atZone(ZoneOffset.UTC)} and attached a time zone by hand,
 * the assertions would be off by 8 hours.
 */
@SpringBootTest
@ActiveProfiles("dev")
@Transactional
@DisplayName("End-to-end regression of the chat timestamps across time zones")
class AgentChatTimestampIntegrationTest {

    /** A fixed time, 2026-07-10T13:21:42.123Z, which is 21:21:42.123 in Beijing */
    private static final long WRITTEN_INSTANT = 1783689702123L;

    /** The wall-clock time for the same moment with a +08 connection time zone */
    private static final LocalDateTime WALL_CLOCK_IN_SHANGHAI = LocalDateTime.of(2026, 7, 10, 21, 21, 42, 123_000_000);

    @BeforeAll
    static void checkDependencies() {
        IntegrationTestEnvironment.requireDatabaseAndRedis();
    }

    /**
     * Only changes the connection time zone of the data source to +08 for this test, without changing the
     * configuration file.
     * This reproduces how production reads the time (+08), even if the local dev configuration uses UTC.
     */
    @DynamicPropertySource
    static void connectWithNonUtcTimezone(DynamicPropertyRegistry registry) {
        String url = IntegrationTestEnvironment.resolveDatasourceUrl();
        if (url == null || url.isBlank()) {
            return;
        }
        String shanghai = withServerTimezone(url, "Asia/Shanghai");
        registry.add("spring.datasource.druid.url", () -> shanghai);
        registry.add("spring.datasource.url", () -> shanghai);
    }

    @Autowired
    private AgentChatHistoryService agentChatHistoryService;

    @Autowired
    private JdbcTemplate jdbc;

    @Autowired
    private MybatisPlusInterceptor mybatis;

    @Test
    @DisplayName("The session timestamp equals the time it was written, not a value shifted by a time zone")
    void sessionTimestampPointsToWrittenInstant() {
        String agentId = uniqueId("agent");
        String sessionId = uniqueId("session");
        insertMessage(agentId, sessionId, WRITTEN_INSTANT);

        PageData<AgentChatSessionDTO> page = agentChatHistoryService.getSessionListByAgentId(
                Map.of("agentId", agentId, Constant.PAGE, 1, Constant.LIMIT, 10));

        assertEquals(1, page.getList().size(), "There should be exactly one session");
        AgentChatSessionDTO session = page.getList().get(0);
        assertEquals(WRITTEN_INSTANT, session.getCreatedAtTimestamp(),
                "The session timestamp must be the absolute time it was written. If it is off by 8 hours, the code attaches a time zone to a LocalDateTime again");
        assertEquals(WALL_CLOCK_IN_SHANGHAI, session.getCreatedAt(),
                "The compatibility field must keep the old meaning: the wall-clock time read with a +08 connection time zone");
    }

    @Test
    @DisplayName("Sessions with the same last message time are sorted by session ID, so pages do not repeat or miss any")
    void tiedSessionTimestampsHaveStablePageOrder() {
        String agentId = uniqueId("agent");
        for (String sessionId : List.of("b", "a", "c")) {
            insertMessage(agentId, agentId + sessionId, WRITTEN_INSTANT);
        }
        insertMessage(agentId, agentId + "d", WRITTEN_INSTANT - 1);

        for (int page = 1; page <= 2; page++) {
            PageData<AgentChatSessionDTO> result = agentChatHistoryService.getSessionListByAgentId(
                    Map.of("agentId", agentId, Constant.PAGE, page, Constant.LIMIT, 2));
            assertEquals(4, result.getTotal());
            assertEquals(page == 1 ? List.of(agentId + "c", agentId + "b") : List.of(agentId + "a", agentId + "d"),
                    result.getList().stream().map(AgentChatSessionDTO::getSessionId).toList());
        }
    }

    @Test
    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    @DisplayName("A session added after the total was read does not push out a record of the last page")
    void countAndRowsSeeTheSameSessions() {
        String agentId = uniqueId("agent");
        List<InnerInterceptor> original = new ArrayList<>(mybatis.getInterceptors());
        try {
            insertMessage(agentId, agentId + "a", WRITTEN_INSTANT);
            insertMessage(agentId, agentId + "b", WRITTEN_INSTANT + 1);
            // The pagination plugin has read the total. Before the list query runs, commit a new session on
            // another database connection.
            mybatis.addInnerInterceptor(new InnerInterceptor() {
                @Override
                public void beforeQuery(Executor executor, MappedStatement statement, Object parameter,
                        RowBounds bounds, ResultHandler handler, BoundSql sql) {
                    if (statement.getId().endsWith(".selectSessionPage")
                            && parameter instanceof Map<?, ?> params && agentId.equals(params.get("agentId"))) {
                        CompletableFuture.runAsync(() -> insertMessage(agentId, agentId + "c", WRITTEN_INSTANT + 2))
                                .join();
                    }
                }
            });
            PageData<AgentChatSessionDTO> result = agentChatHistoryService.getSessionListByAgentId(
                    Map.of("agentId", agentId, Constant.PAGE, 1, Constant.LIMIT, 2));
            assertEquals(3, jdbc.queryForObject(
                    "SELECT COUNT(*) FROM ai_agent_chat_history WHERE agent_id = ?", Integer.class, agentId));
            assertEquals(2, result.getTotal());
            assertEquals(List.of(agentId + "b", agentId + "a"),
                    result.getList().stream().map(AgentChatSessionDTO::getSessionId).toList());
        } finally {
            mybatis.setInterceptors(original);
            jdbc.update("DELETE FROM ai_agent_chat_history WHERE agent_id = ?", agentId);
        }
    }

    @Test
    @DisplayName("The message timestamp equals the time it was written, from the same source as the session time")
    void messageTimestampPointsToWrittenInstant() {
        String agentId = uniqueId("agent");
        String sessionId = uniqueId("session");
        insertMessage(agentId, sessionId, WRITTEN_INSTANT);

        List<AgentChatHistoryDTO> messages = agentChatHistoryService.getChatHistoryBySessionId(agentId, sessionId);

        assertEquals(1, messages.size(), "There should be exactly one message");
        assertEquals(WRITTEN_INSTANT, messages.get(0).getCreatedAtTimestamp());
        assertEquals(WRITTEN_INSTANT, messages.get(0).getCreatedAt().getTime(),
                "The compatibility field must keep the old meaning: the same as the absolute time in the database");
    }

    /** Write with setTimestamp, which works like the application writing with the connection time zone */
    private void insertMessage(String agentId, String sessionId, long instant) {
        Timestamp timestamp = new Timestamp(instant);
        jdbc.update("INSERT INTO ai_agent_chat_history"
                + " (mac_address, agent_id, session_id, chat_type, content, created_at, updated_at)"
                + " VALUES (?, ?, ?, ?, ?, ?, ?)",
                "aa:bb:cc:dd:ee:ff", agentId, sessionId, 1, "Time zone regression test", timestamp, timestamp);
    }

    private static String uniqueId(String prefix) {
        return prefix + "-" + UUID.randomUUID().toString().replace("-", "").substring(0, 12);
    }

    /** Replace serverTimezone in the connection string with the given value, or add it if it is missing */
    static String withServerTimezone(String url, String zone) {
        if (url.contains("serverTimezone=")) {
            return url.replaceAll("serverTimezone=[^&]*", "serverTimezone=" + zone);
        }
        String separator = url.contains("?") ? "&" : "?";
        return url + separator + "serverTimezone=" + zone;
    }
}
