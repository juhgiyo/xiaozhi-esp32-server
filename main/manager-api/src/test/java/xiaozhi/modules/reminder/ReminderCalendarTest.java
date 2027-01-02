package xiaozhi.modules.reminder;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.time.Instant;
import java.time.LocalDate;
import java.util.List;

import org.junit.jupiter.api.Test;

import xiaozhi.modules.reminder.entity.ReminderEntity;
import xiaozhi.modules.reminder.service.ReminderCalendar;

class ReminderCalendarTest {

    @Test
    void once() {
        assertDates(rule("none", 1, "2027-01-04"), "2027-01-01", "2027-01-04");
        assertDates(rule("none", 1, "2027-01-04"), "2027-01-05");
    }

    @Test
    void everyDayAndEveryThirdDay() {
        assertDates(rule("day", 1, "2027-01-04"), "2027-01-01", "2027-01-04", "2027-01-05", "2027-01-06");
        assertDates(rule("day", 3, "2027-01-04"), "2027-01-08", "2027-01-10", "2027-01-13", "2027-01-16");
    }

    @Test
    void weekdaysAndWeekends() {
        // January 1, 2027 is a Friday
        ReminderEntity weekdays = rule("week", 1, "2027-01-01");
        weekdays.setRepeatDays("1,2,3,4,5");
        assertDates(weekdays, "2027-01-01", "2027-01-01", "2027-01-04", "2027-01-05");
        ReminderEntity weekends = rule("week", 1, "2027-01-01");
        weekends.setRepeatDays("0,6");
        assertDates(weekends, "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-09");
    }

    @Test
    void weeklyUsesTheDayOfTheFirstDate() {
        assertDates(rule("week", 1, "2027-01-06"), "2027-01-07", "2027-01-13", "2027-01-20", "2027-01-27");
    }

    @Test
    void everySecondWeekOnChosenDays() {
        ReminderEntity r = rule("week", 2, "2027-01-06");
        r.setRepeatDays("1,3");
        // Monday, January 4 is before the start. Weeks start on Sunday
        assertDates(r, "2027-01-01", "2027-01-06", "2027-01-18", "2027-01-20");
    }

    @Test
    void shortMonthsUseTheirLastDay() {
        assertDates(rule("month", 1, "2027-01-31"), "2027-02-01", "2027-02-28", "2027-03-31", "2027-04-30");
        assertDates(rule("month", 2, "2027-01-15"), "2027-01-16", "2027-03-15", "2027-05-15", "2027-07-15");
    }

    @Test
    void everyYearAlsoFromLeapDay() {
        assertDates(rule("year", 1, "2028-02-29"), "2028-01-01", "2028-02-29", "2029-02-28", "2030-02-28");
        assertDates(rule("year", 2, "2027-05-05"), "2027-05-06", "2029-05-05", "2031-05-05", "2033-05-05");
    }

    @Test
    void endsOnADateOrAfterANumberOfDates() {
        ReminderEntity until = rule("day", 1, "2027-01-04");
        until.setEndDate(LocalDate.parse("2027-01-05"));
        assertDates(until, "2027-01-01", "2027-01-04", "2027-01-05");

        ReminderEntity count = rule("day", 2, "2027-01-04");
        count.setEndCount(3);
        assertDates(count, "2027-01-05", "2027-01-06", "2027-01-08");
        assertDates(count, "2027-01-09");
    }

    @Test
    void aRuleWithoutDatesEnds() {
        ReminderEntity r = rule("week", 1, "2027-01-04");
        r.setRepeatDays("9");
        assertDates(r, "2027-01-01");
    }

    @Test
    void theTimeStaysTheSameWhenTheClockChanges() {
        ReminderEntity r = rule("day", 1, "2027-01-01");
        r.setTime("07:00");
        // The clocks change on March 14 and November 7, 2027
        assertEquals("2027-03-13T15:00:00Z", planned(r, "2027-03-13"));
        assertEquals("2027-03-14T14:00:00Z", planned(r, "2027-03-14"));
        assertEquals("2027-11-06T14:00:00Z", planned(r, "2027-11-06"));
        assertEquals("2027-11-07T15:00:00Z", planned(r, "2027-11-07"));
    }

    @Test
    void aTimeThatDoesNotExistMovesAndOneThatExistsTwiceIsTheFirst() {
        ReminderEntity r = rule("day", 1, "2027-01-01");
        r.setTime("02:30");
        assertEquals("2027-03-14T10:30:00Z", planned(r, "2027-03-14")); // 3:30 in summer time
        r.setTime("01:30");
        assertEquals("2027-11-07T08:30:00Z", planned(r, "2027-11-07")); // Still summer time
    }

    @Test
    void earlyRemindersComeInOrder() {
        ReminderEntity r = rule("none", 1, "2027-01-04");
        r.setEarlyMinutes("10,1440");
        long planned = 1_800_000_000_000L;
        long minute = 60_000;
        assertEquals(planned - 1440 * minute, ReminderCalendar.nextPoint(r, planned, planned - 2000 * minute));
        assertEquals(planned - 10 * minute, ReminderCalendar.nextPoint(r, planned, planned - 1440 * minute));
        assertEquals(planned, ReminderCalendar.nextPoint(r, planned, planned - 10 * minute));
        assertEquals(planned, ReminderCalendar.nextPoint(r, planned, planned + minute));
    }

    private static ReminderEntity rule(String unit, int interval, String start) {
        ReminderEntity r = new ReminderEntity();
        r.setRepeatUnit(unit);
        r.setRepeatInterval(interval);
        r.setStartDate(LocalDate.parse(start));
        r.setTimeZone("America/Los_Angeles");
        return r;
    }

    private static void assertDates(ReminderEntity r, String from, String... expected) {
        assertEquals(List.of(expected), ReminderCalendar.dates(r, LocalDate.parse(from), LocalDate.MAX, 3).stream()
                .map(LocalDate::toString).toList());
    }

    private static String planned(ReminderEntity r, String date) {
        return Instant.ofEpochMilli(ReminderCalendar.plannedAt(r, LocalDate.parse(date))).toString();
    }
}
