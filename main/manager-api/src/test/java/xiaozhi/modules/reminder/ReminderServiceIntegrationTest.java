package xiaozhi.modules.reminder;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.List;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.transaction.annotation.Transactional;

import xiaozhi.common.exception.RenException;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.service.DeviceService;
import xiaozhi.modules.reminder.dao.ReminderDao;
import xiaozhi.modules.reminder.dao.ReminderOccurrenceDao;
import xiaozhi.modules.reminder.dto.ReminderDTO;
import xiaozhi.modules.reminder.service.ReminderService;
import xiaozhi.modules.reminder.service.impl.ReminderServiceImpl;
import xiaozhi.modules.reminder.vo.ReminderOccurrenceVO;
import xiaozhi.testsupport.IntegrationTestEnvironment;

/** The life of a reminder with a real database and a clock that the test moves. Monday, January 4, 2027 */
@SpringBootTest
@ActiveProfiles("dev")
@Transactional
class ReminderServiceIntegrationTest {
    private static final Long PARENT = 901L;
    private static final Long STRANGER = 902L;
    private static final String BEAR = "02:00:00:00:00:01";
    private static final String OTHER = "02:00:00:00:00:02";
    private static final LocalDate MONDAY = LocalDate.parse("2027-01-04");

    @Autowired
    private ReminderDao reminderDao;
    @Autowired
    private ReminderOccurrenceDao occurrenceDao;
    private ReminderService service;

    @BeforeAll
    static void checkDependencies() {
        IntegrationTestEnvironment.requireDatabaseAndRedis();
    }

    @BeforeEach
    void setUp() {
        DeviceService devices = Mockito.mock(DeviceService.class);
        Mockito.when(devices.getDeviceByMacAddress(BEAR)).thenReturn(device(PARENT));
        Mockito.when(devices.getDeviceByMacAddress(OTHER)).thenReturn(device(STRANGER));
        service = new ReminderServiceImpl(reminderDao, occurrenceDao, devices);
    }

    @Test
    void aChoreIsAnnouncedEarlyOnTimeAndAgainUntilItIsMissed() {
        create(chore("19:30"), "12:00");
        assertEquals("chore", service.upcoming(BEAR, at("19:19")).kind());
        assertEquals(60, service.upcoming(BEAR, at("19:19")).inSeconds());
        assertTrue(service.due(BEAR, at("19:19")).isEmpty());

        ReminderOccurrenceVO early = announce("19:20");
        assertTrue(early.getEarly());
        assertEquals(10, early.getMinutesLeft());
        for (String time : List.of("19:30", "19:40", "19:50", "20:00")) {
            assertEquals(List.of(), service.due(BEAR, at(time) - 1000), "Too early for " + time);
            assertFalse(announce(time).getEarly());
        }
        service.tick(at("20:29"));
        assertEquals("pending", status());
        assertTrue(service.due(BEAR, at("20:29")).isEmpty());
        service.tick(at("20:31"));
        assertEquals("missed", status());
        // The child can still say later that it is done
        assertTrue(service.answer(BEAR, early.getId(), true, 0, at("21:00")));
        assertEquals("done", status());
    }

    @Test
    void doneStopsTheAnnouncementsAlsoBeforeTheTime() {
        create(chore("19:30"), "12:00");
        String id = announce("19:20").getId();
        assertTrue(service.answer(BEAR, id, true, 0, at("19:21")));
        assertTrue(service.due(BEAR, at("19:31")).isEmpty());
        assertEquals("done", status());
        assertFalse(service.answer(BEAR, id, true, 0, at("19:22")));
    }

    @Test
    void laterMovesTheAnnouncement() {
        create(chore("19:30"), "12:00");
        String id = announce("19:30").getId();
        assertTrue(service.answer(BEAR, id, false, 45, at("19:31")));
        assertTrue(service.due(BEAR, at("20:15")).isEmpty());
        assertEquals(id, announce("20:16").getId());
        assertEquals(1, service.due(BEAR, at("20:26")).size());
    }

    @Test
    void theSameReportTwiceUsesOnlyOneRepetition() {
        create(chore("19:30"), "12:00");
        String id = announce("19:30").getId();
        service.announced(BEAR, List.of(id), at("19:30") + 500);
        assertEquals(1, service.due(BEAR, at("19:40")).get(0).getAnnouncedTimes());
    }

    @Test
    void withoutRepetitionItIsOnlyAnnounced() {
        ReminderDTO dto = chore("19:30");
        dto.setAgainTimes(0);
        create(dto, "12:00");
        announce("19:30");
        service.tick(at("21:00"));
        assertEquals("announced", status());
    }

    @Test
    void aDeviceThatWasOffAnnouncesOnlyWhatIsNotTooLate() {
        create(chore("19:30"), "12:00");
        // Off during the early reminder: only the real one comes
        ReminderOccurrenceVO late = service.due(BEAR, at("19:55")).get(0);
        assertEquals(-25, late.getMinutesLeft());
        assertTrue(service.due(BEAR, at("20:01")).isEmpty());
        assertEquals("missed", status());
    }

    @Test
    void anEarlyReminderThatWasNotPossibleDoesNotCloseTheReminder() {
        ReminderDTO dto = chore("19:30");
        dto.setEarlyMinutes(List.of(300, 10));
        create(dto, "12:00");
        service.tick(at("16:00"));
        assertEquals("pending", status());
        assertTrue(service.due(BEAR, at("16:00")).isEmpty());
        assertTrue(announce("19:20").getEarly());
    }

    @Test
    void alarmsOfTheNextDayAreKnownInAdvance() {
        ReminderDTO dto = chore("07:00");
        dto.setKind("alarm");
        dto.setEarlyMinutes(null);
        dto.setRepeatUnit("day");
        create(dto, "08:00");
        service.tick(at("12:00"));
        assertEquals(List.of(19 * 3600L), service.upcoming(BEAR, at("12:00")).alarms());
        assertEquals(1, occurrenceDao.selectCount(null));
        service.tick(at("12:01"));
        assertEquals(1, occurrenceDao.selectCount(null), "The regular work must not create a date twice");
    }

    @Test
    void onlyTheAlarmItselfRings() {
        ReminderDTO alarm = chore("19:30");
        alarm.setKind("alarm");
        create(alarm, "12:00");
        create(chore("19:30"), "12:00");
        assertFalse(service.upcoming(BEAR, at("19:10")).ring(), "An early reminder must not ring");
        service.announced(BEAR, service.due(BEAR, at("19:20")).stream().map(ReminderOccurrenceVO::getId).toList(),
                at("19:20"));
        assertTrue(service.upcoming(BEAR, at("19:29")).ring(), "It must ring also if a chore has the same time");
        assertTrue(service.upcoming(BEAR, at("19:31")).ring());
    }

    @Test
    void aNewTimeStartsAgainButANewTitleDoesNot() {
        ReminderDTO dto = chore("19:30");
        String id = create(dto, "12:00");
        announce("19:30");
        dto.setTitle("Brush teeth well");
        service.update(PARENT, id, dto, at("19:31"));
        assertTrue(service.due(BEAR, at("19:32")).isEmpty());
        assertEquals("Brush teeth well", service.due(BEAR, at("19:40")).get(0).getTitle());

        dto.setTime("20:00");
        service.update(PARENT, id, dto, at("19:41"));
        assertTrue(service.due(BEAR, at("19:42")).isEmpty());
        assertEquals(0, announce("20:00").getAnnouncedTimes());
    }

    @Test
    void pausedSkippedAndDeletedRemindersStayQuiet() {
        String id = create(chore("19:30"), "12:00");
        service.setEnabled(PARENT, id, false, at("13:00"));
        assertTrue(service.due(BEAR, at("19:30")).isEmpty());
        assertTrue(service.day(PARENT, BEAR, MONDAY, at("13:00")).isEmpty());
        service.setEnabled(PARENT, id, true, at("14:00"));
        assertEquals(1, service.due(BEAR, at("19:30")).size());

        service.setStatus(PARENT, id, MONDAY, "skipped", at("15:00"));
        assertTrue(service.due(BEAR, at("19:30")).isEmpty());
        service.setStatus(PARENT, id, MONDAY, "pending", at("15:01"));
        assertEquals(1, service.due(BEAR, at("19:20")).size());

        service.delete(PARENT, id, at("16:00"));
        assertTrue(service.due(BEAR, at("19:30")).isEmpty());
        assertTrue(service.list(PARENT, BEAR, at("16:00")).isEmpty());
        service.restore(PARENT, id, at("16:01"));
        assertEquals(1, service.due(BEAR, at("19:30")).size());

        service.delete(PARENT, id, at("16:00"));
        service.tick(at("16:01") + 24 * 3600_000L);
        assertEquals(0, occurrenceDao.selectCount(null));
        assertThrows(RenException.class, () -> service.restore(PARENT, id, at("17:00")));
    }

    @Test
    void aFarDayShowsItsRemindersAndCanBeSkipped() {
        ReminderDTO dto = chore("19:30");
        dto.setRepeatUnit("week");
        String id = create(dto, "12:00");
        LocalDate later = MONDAY.plusWeeks(3);
        ReminderOccurrenceVO far = service.day(PARENT, BEAR, later, at("12:00")).get(0);
        assertNull(far.getId());
        service.setStatus(PARENT, id, later, "skipped", at("12:00"));
        assertEquals("skipped", service.day(PARENT, BEAR, later, at("12:00")).get(0).getStatus());
        assertThrows(RenException.class,
                () -> service.setStatus(PARENT, id, later.plusDays(1), "skipped", at("12:00")));
    }

    @Test
    void nobodyElseCanReadOrChangeThem() {
        ReminderDTO dto = chore("19:30");
        String id = create(dto, "12:00");
        long now = at("19:30");
        String occurrence = service.due(BEAR, now).get(0).getId();
        assertTrue(service.list(STRANGER, null, now).isEmpty());
        assertTrue(service.list(STRANGER, BEAR, now).isEmpty());
        assertTrue(service.day(STRANGER, BEAR, MONDAY, now).isEmpty());
        assertThrows(RenException.class, () -> service.update(STRANGER, id, dto, now));
        assertThrows(RenException.class, () -> service.delete(STRANGER, id, now));
        assertThrows(RenException.class, () -> service.setEnabled(STRANGER, id, false, now));
        assertThrows(RenException.class, () -> service.setStatus(STRANGER, id, MONDAY, "done", now));
        assertThrows(RenException.class, () -> service.create(STRANGER, chore("20:00"), at("12:00")));
        service.delete(PARENT, id, now);
        assertThrows(RenException.class, () -> service.restore(STRANGER, id, now));
        service.restore(PARENT, id, now);

        assertTrue(service.due(OTHER, now).isEmpty());
        assertNull(service.upcoming(OTHER, now).inSeconds());
        assertFalse(service.answer(OTHER, occurrence, true, 0, now));
        service.announced(OTHER, List.of(occurrence), now);
        assertEquals(0, service.due(BEAR, now).get(0).getAnnouncedTimes());
    }

    @Test
    void aTimeInThePastIsRefused() {
        assertThrows(RenException.class, () -> create(chore("11:00"), "12:00"));
        ReminderDTO daily = chore("11:00");
        daily.setRepeatUnit("day");
        create(daily, "12:00");
        assertTrue(service.day(PARENT, BEAR, MONDAY, at("12:00")).isEmpty(), "Today it was already too late");
        assertEquals(MONDAY.plusDays(1), service.list(PARENT, BEAR, at("12:00")).get(0).getNextDates().get(0));
    }

    private String create(ReminderDTO dto, String time) {
        return service.create(PARENT, dto, at(time)).getId();
    }

    private ReminderOccurrenceVO announce(String time) {
        List<ReminderOccurrenceVO> due = service.due(BEAR, at(time));
        assertEquals(1, due.size(), "Due at " + time);
        service.announced(BEAR, List.of(due.get(0).getId()), at(time));
        return due.get(0);
    }

    private String status() {
        return service.day(PARENT, BEAR, MONDAY, at("23:00")).get(0).getStatus();
    }

    private static long at(String time) {
        return LocalDateTime.parse(MONDAY + "T" + time).atZone(ZoneId.of("America/Los_Angeles")).toInstant()
                .toEpochMilli();
    }

    private static DeviceEntity device(Long userId) {
        DeviceEntity device = new DeviceEntity();
        device.setUserId(userId);
        return device;
    }

    private static ReminderDTO chore(String time) {
        ReminderDTO dto = new ReminderDTO();
        dto.setMacAddress(BEAR);
        dto.setKind("chore");
        dto.setTitle("Brush teeth");
        dto.setStartDate(MONDAY);
        dto.setTime(time);
        dto.setTimeZone("America/Los_Angeles");
        dto.setRepeatUnit("none");
        dto.setEarlyMinutes(List.of(10));
        dto.setAgainMinutes(10);
        dto.setAgainTimes(3);
        return dto;
    }
}
