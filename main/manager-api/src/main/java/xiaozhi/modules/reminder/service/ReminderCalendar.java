package xiaozhi.modules.reminder.service;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import org.apache.commons.lang3.StringUtils;

import xiaozhi.modules.reminder.entity.ReminderEntity;

/** Calculates the dates and the points in time of a reminder. Has no state and no database */
public final class ReminderCalendar {
    /** No search looks further than this, so a rule without dates ends. 99 years are enough for every interval */
    private static final int MAX_DAYS = 99 * 366;

    private ReminderCalendar() {
    }

    /** The dates of a reminder from {@code from} to {@code to}, both included, at most {@code limit} */
    public static List<LocalDate> dates(ReminderEntity r, LocalDate from, LocalDate to, int limit) {
        List<LocalDate> result = new ArrayList<>();
        LocalDate start = r.getStartDate();
        boolean repeats = !"none".equals(r.getRepeatUnit());
        boolean counts = repeats && r.getEndCount() != null;
        // Dates before "from" only matter for the number of dates
        LocalDate day = !counts && from.isAfter(start) ? from : start;
        LocalDate last = repeats ? earlier(to, r.getEndDate()) : earlier(to, start);
        last = earlier(last, start.plusDays(MAX_DAYS));
        int count = 0;
        for (; !day.isAfter(last) && result.size() < limit; day = day.plusDays(1)) {
            if (!matches(r, day)) {
                continue;
            }
            if (counts && ++count > r.getEndCount()) {
                break;
            }
            if (!day.isBefore(from)) {
                result.add(day);
            }
        }
        return result;
    }

    /** Whether the repeat rule contains a date on or after the start, without looking at the end */
    private static boolean matches(ReminderEntity r, LocalDate day) {
        LocalDate start = r.getStartDate();
        int every = r.getRepeatInterval();
        switch (r.getRepeatUnit()) {
            case "none":
                return day.equals(start);
            case "day":
                return ChronoUnit.DAYS.between(start, day) % every == 0;
            case "week":
                List<Integer> days = numbers(r.getRepeatDays());
                int weekday = weekday(day);
                if (days.isEmpty() ? weekday != weekday(start) : !days.contains(weekday)) {
                    return false;
                }
                // Weeks start on Sunday
                LocalDate firstWeek = start.minusDays(weekday(start));
                return ChronoUnit.DAYS.between(firstWeek, day) / 7 % every == 0;
            case "month":
                return sameDayOfMonth(start, day) && months(start, day) % every == 0;
            case "year":
                return sameDayOfMonth(start, day) && months(start, day) % (12L * every) == 0;
            default:
                return false;
        }
    }

    /** 0 is Sunday */
    private static int weekday(LocalDate day) {
        return day.getDayOfWeek().getValue() % 7;
    }

    private static long months(LocalDate start, LocalDate day) {
        return (day.getYear() - start.getYear()) * 12L + day.getMonthValue() - start.getMonthValue();
    }

    /** Shorter months use their last day */
    private static boolean sameDayOfMonth(LocalDate start, LocalDate day) {
        return day.getDayOfMonth() == Math.min(start.getDayOfMonth(), day.lengthOfMonth());
    }

    private static LocalDate earlier(LocalDate a, LocalDate b) {
        return b == null || a.isBefore(b) ? a : b;
    }

    /**
     * The planned time of a date. A time that does not exist, when the clock goes forward, moves one hour later. Of a
     * time that exists twice, this is the first
     */
    public static long plannedAt(ReminderEntity r, LocalDate date) {
        return LocalDateTime.of(date, LocalTime.parse(r.getTime())).atZone(zone(r)).toInstant().toEpochMilli();
    }

    /** The first early reminder after a point in time, or the planned time */
    public static long nextPoint(ReminderEntity r, long plannedAt, long after) {
        long next = plannedAt;
        for (int minutes : numbers(r.getEarlyMinutes())) {
            long point = plannedAt - minutes * 60_000L;
            if (point > after && point < next) {
                next = point;
            }
        }
        return next;
    }

    public static ZoneId zone(ReminderEntity r) {
        return ZoneId.of(r.getTimeZone());
    }

    /** Reads a list of numbers such as "1,3,5" */
    public static List<Integer> numbers(String text) {
        return StringUtils.isBlank(text) ? List.of() : Arrays.stream(text.split(",")).map(Integer::valueOf).toList();
    }
}
