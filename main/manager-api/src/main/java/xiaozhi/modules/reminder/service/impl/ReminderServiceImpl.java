package xiaozhi.modules.reminder.service.impl;

import static xiaozhi.modules.reminder.entity.ReminderOccurrenceEntity.ANNOUNCED;
import static xiaozhi.modules.reminder.entity.ReminderOccurrenceEntity.DONE;
import static xiaozhi.modules.reminder.entity.ReminderOccurrenceEntity.MISSED;
import static xiaozhi.modules.reminder.entity.ReminderOccurrenceEntity.PENDING;
import static xiaozhi.modules.reminder.entity.ReminderOccurrenceEntity.SKIPPED;

import java.time.DateTimeException;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.function.Function;
import java.util.stream.Collectors;

import org.apache.commons.lang3.StringUtils;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.UpdateWrapper;

import lombok.AllArgsConstructor;
import xiaozhi.common.exception.ErrorCode;
import xiaozhi.common.exception.RenException;
import xiaozhi.common.utils.ConvertUtils;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.service.DeviceService;
import xiaozhi.modules.reminder.dao.ReminderDao;
import xiaozhi.modules.reminder.dao.ReminderOccurrenceDao;
import xiaozhi.modules.reminder.dto.ReminderDTO;
import xiaozhi.modules.reminder.entity.ReminderEntity;
import xiaozhi.modules.reminder.entity.ReminderOccurrenceEntity;
import xiaozhi.modules.reminder.service.ReminderCalendar;
import xiaozhi.modules.reminder.service.ReminderService;
import xiaozhi.modules.reminder.vo.ReminderOccurrenceVO;
import xiaozhi.modules.reminder.vo.ReminderVO;

/**
 * A reminder has one row for each date, the occurrence. It is created about a day before its first announcement.
 * {@code nextAt} is the time of its next announcement: an early one, the planned one, or a repeated one. It is empty
 * after the last one
 */
@Service
@AllArgsConstructor
public class ReminderServiceImpl implements ReminderService {
    private static final long MINUTE = 60_000L;
    private static final long DAY = 24 * 60 * MINUTE;
    /** An announcement can be this late, for example because the device was off */
    private static final long GRACE = 30 * MINUTE;
    private static final int MAX_REMINDERS = 200;
    private static final int MAX_ALARMS = 5;

    private final ReminderDao reminderDao;
    private final ReminderOccurrenceDao occurrenceDao;
    private final DeviceService deviceService;

    // ---------- Console ----------

    @Override
    public List<ReminderVO> list(Long userId, String macAddress, long now) {
        return reminders(userId, macAddress).stream()
                .sorted(Comparator.comparing(ReminderEntity::getTime).thenComparing(ReminderEntity::getTitle))
                .map(r -> toVO(r, now)).toList();
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public ReminderVO create(Long userId, ReminderDTO dto, long now) {
        checkDevice(userId, dto.getMacAddress());
        if (reminderDao.selectCount(new QueryWrapper<ReminderEntity>().eq("user_id", userId)) >= MAX_REMINDERS) {
            throw new RenException(ErrorCode.REMINDER_TOO_MANY);
        }
        ReminderEntity r = toEntity(dto);
        checkFuture(r, now);
        r.setUserId(userId);
        r.setEnabled(true);
        r.setValidFrom(now);
        reminderDao.insert(r);
        prepare(r, now);
        return toVO(r, now);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public ReminderVO update(Long userId, String id, ReminderDTO dto, long now) {
        ReminderEntity old = owned(userId, id);
        if (!old.getMacAddress().equalsIgnoreCase(dto.getMacAddress())) {
            checkDevice(userId, dto.getMacAddress());
        }
        ReminderEntity r = toEntity(dto);
        r.setId(old.getId());
        r.setUserId(old.getUserId());
        r.setEnabled(old.getEnabled());
        r.setValidFrom(old.getValidFrom());
        // A new title must not start the announcements of today again, but a new time must
        boolean moved = !schedule(r).equals(schedule(old));
        if (moved) {
            checkFuture(r, now);
            r.setValidFrom(now);
            LocalDate today = today(r, now);
            occurrenceDao.delete(new QueryWrapper<ReminderOccurrenceEntity>().eq("reminder_id", id)
                    .and(w -> w.eq("status", PENDING)
                            .or(o -> o.in("status", MISSED, ANNOUNCED, SKIPPED).ge("`date`", today))));
        }
        reminderDao.updateById(r);
        prepare(r, now);
        return toVO(r, now);
    }

    @Override
    public List<LocalDate> preview(ReminderDTO dto, long now) {
        return nextDates(toEntity(dto), now);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void setEnabled(Long userId, String id, boolean enabled, long now) {
        ReminderEntity r = owned(userId, id);
        if (enabled == r.getEnabled()) {
            return;
        }
        r.setEnabled(enabled);
        if (enabled) {
            // What was planned during the pause does not count
            occurrenceDao.delete(new QueryWrapper<ReminderOccurrenceEntity>().eq("reminder_id", id)
                    .eq("status", PENDING));
            r.setValidFrom(now);
        }
        reminderDao.updateById(r);
        prepare(r, now);
    }

    @Override
    public void delete(Long userId, String id, long now) {
        ReminderEntity r = owned(userId, id);
        r.setDeletedAt(now);
        reminderDao.updateById(r);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void restore(Long userId, String id, long now) {
        ReminderEntity r = reminderDao.selectById(id);
        if (r == null || !r.getUserId().equals(userId)) {
            throw new RenException(ErrorCode.REMINDER_NOT_EXIST);
        }
        r.setDeletedAt(null);
        reminderDao.updateById(r);
        prepare(r, now);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void deleteByUserId(Long userId) {
        remove(reminderDao.selectList(new QueryWrapper<ReminderEntity>().eq("user_id", userId)));
    }

    @Override
    public List<ReminderOccurrenceVO> day(Long userId, String macAddress, LocalDate date, long now) {
        List<ReminderEntity> reminders = reminders(userId, macAddress);
        Map<String, ReminderOccurrenceEntity> rows = occurrences(reminders, w -> w.eq("`date`", date)).stream()
                .collect(Collectors.toMap(ReminderOccurrenceEntity::getReminderId, Function.identity()));
        List<ReminderOccurrenceVO> result = new ArrayList<>();
        for (ReminderEntity r : reminders) {
            ReminderOccurrenceEntity o = rows.get(r.getId());
            // Dates that are far away have no row yet
            if (o == null && r.getEnabled() && !ReminderCalendar.dates(r, date, date, 1).isEmpty()
                    && ReminderCalendar.plannedAt(r, date) >= Math.max(now, r.getValidFrom())) {
                o = occurrence(r, date, now);
            }
            if (o != null && (r.getEnabled() || !PENDING.equals(o.getStatus()))) {
                result.add(toVO(r, o, now));
            }
        }
        result.sort(Comparator.comparing(ReminderOccurrenceVO::getTime));
        return result;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void setStatus(Long userId, String id, LocalDate date, String status, long now) {
        ReminderEntity r = owned(userId, id);
        ReminderOccurrenceEntity o = occurrenceDao.selectOne(
                new QueryWrapper<ReminderOccurrenceEntity>().eq("reminder_id", id).eq("`date`", date));
        if (o == null) {
            if (ReminderCalendar.dates(r, date, date, 1).isEmpty()) {
                throw new RenException(ErrorCode.REMINDER_NOT_EXIST);
            }
            o = occurrence(r, date, now);
            occurrenceDao.insert(o);
        }
        UpdateWrapper<ReminderOccurrenceEntity> change = new UpdateWrapper<ReminderOccurrenceEntity>()
                .eq("id", o.getId()).set("status", status);
        if (PENDING.equals(status)) {
            // A time that has passed is not announced again, but can still be confirmed
            change.set("closed_at", null).set("next_at",
                    o.getPlannedAt() > now ? ReminderCalendar.nextPoint(r, o.getPlannedAt(), now) : null);
        } else {
            change.set("closed_at", now).set("next_at", null);
        }
        occurrenceDao.update(null, change);
    }

    // ---------- Device and Python server ----------

    @Override
    public Upcoming upcoming(String macAddress, long now) {
        Map<String, ReminderEntity> reminders = active(macAddress);
        List<ReminderOccurrenceEntity> pending = pending(reminders, now);
        ReminderOccurrenceEntity next = pending.stream().filter(o -> o.getNextAt() != null)
                .min(Comparator.comparing(ReminderOccurrenceEntity::getNextAt)).orElse(null);
        List<Long> alarms = pending.stream()
                .filter(o -> "alarm".equals(reminders.get(o.getReminderId()).getKind()))
                .map(ReminderOccurrenceEntity::getPlannedAt).filter(at -> at > now && at <= now + DAY).sorted()
                .limit(MAX_ALARMS).map(at -> seconds(at, now)).toList();
        if (next == null) {
            return new Upcoming(null, null, false, alarms);
        }
        // An alarm rings also if it is announced together with a chore. Its early reminder does not ring
        long at = Math.max(next.getNextAt(), now);
        boolean ring = pending.stream().anyMatch(o -> o.getNextAt() != null && o.getNextAt() <= at
                && o.getPlannedAt() <= at && "alarm".equals(reminders.get(o.getReminderId()).getKind()));
        return new Upcoming(reminders.get(next.getReminderId()).getKind(), seconds(next.getNextAt(), now), ring,
                alarms);
    }

    /** Rounded up, so that the announcement is due when the device asks for it */
    private static long seconds(long at, long now) {
        return Math.max(0, (at - now + 999) / 1000);
    }

    @Override
    public List<ReminderOccurrenceVO> due(String macAddress, long now) {
        Map<String, ReminderEntity> reminders = active(macAddress);
        return pending(reminders, now).stream().filter(o -> o.getNextAt() != null && o.getNextAt() <= now)
                .sorted(Comparator.comparing(ReminderOccurrenceEntity::getPlannedAt))
                .map(o -> toVO(reminders.get(o.getReminderId()), o, now)).toList();
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void announced(String macAddress, List<String> occurrenceIds, long now) {
        Map<String, ReminderEntity> reminders = active(macAddress);
        for (ReminderOccurrenceEntity o : pending(reminders, now)) {
            // Without this check, a message that arrives twice would use up a repetition
            if (!occurrenceIds.contains(o.getId()) || o.getNextAt() == null || o.getNextAt() > now) {
                continue;
            }
            ReminderEntity r = reminders.get(o.getReminderId());
            UpdateWrapper<ReminderOccurrenceEntity> change = pendingRow(o).set("announced_at", now);
            if (now < o.getPlannedAt()) {
                change.set("next_at", ReminderCalendar.nextPoint(r, o.getPlannedAt(), now));
            } else {
                int times = o.getAnnouncedTimes() + 1;
                boolean again = times <= r.getAgainTimes();
                change.set("announced_times", times)
                        .set("next_at", again ? now + r.getAgainMinutes() * MINUTE : null);
                if (r.getAgainTimes() == 0) {
                    change.set("status", ANNOUNCED);
                }
            }
            occurrenceDao.update(null, change);
        }
    }

    @Override
    public List<ReminderOccurrenceVO> open(String macAddress, long now) {
        Map<String, ReminderEntity> reminders = active(macAddress);
        return occurrences(reminders.values(), w -> w.in("status", PENDING, ANNOUNCED, MISSED)).stream()
                .filter(o -> o.getDate().equals(today(reminders.get(o.getReminderId()), now))
                        || isOpenNow(o, now))
                .sorted(Comparator.comparing(ReminderOccurrenceEntity::getPlannedAt))
                .map(o -> toVO(reminders.get(o.getReminderId()), o, now)).toList();
    }

    /** Announced a short time ago, also if its date is not today: an early reminder, or one around midnight */
    private static boolean isOpenNow(ReminderOccurrenceEntity o, long now) {
        return PENDING.equals(o.getStatus()) && o.getAnnouncedAt() != null && o.getAnnouncedAt() > now - GRACE;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public boolean answer(String macAddress, String occurrenceId, boolean done, int minutes, long now) {
        if (open(macAddress, now).stream().noneMatch(o -> o.getId().equals(occurrenceId))) {
            return false;
        }
        UpdateWrapper<ReminderOccurrenceEntity> change = new UpdateWrapper<ReminderOccurrenceEntity>()
                .eq("id", occurrenceId).in("status", PENDING, ANNOUNCED, MISSED);
        if (done) {
            change.set("status", DONE).set("closed_at", now).set("next_at", null);
        } else {
            // The repetitions start again after the new time
            change.set("status", PENDING).set("closed_at", null).set("announced_times", 0)
                    .set("next_at", now + Math.min(Math.max(minutes, 1), 24 * 60) * MINUTE);
        }
        return occurrenceDao.update(null, change) > 0;
    }

    // ---------- Regular work ----------

    @Override
    public void tick(long now) {
        List<ReminderEntity> deleted = reminderDao
                .selectList(new QueryWrapper<ReminderEntity>().lt("deleted_at", now - DAY));
        remove(deleted);

        Map<String, ReminderEntity> reminders = reminderDao
                .selectList(new QueryWrapper<ReminderEntity>().isNull("deleted_at").eq("enabled", true)).stream()
                .collect(Collectors.toMap(ReminderEntity::getId, Function.identity()));
        reminders.values().forEach(r -> prepare(r, now));
        pending(reminders, now);
    }

    private void remove(List<ReminderEntity> reminders) {
        for (ReminderEntity r : reminders) {
            occurrenceDao.delete(new QueryWrapper<ReminderOccurrenceEntity>().eq("reminder_id", r.getId()));
            reminderDao.deleteById(r.getId());
        }
    }

    /** Create the rows of all dates whose first announcement is in the next 24 hours */
    private void prepare(ReminderEntity r, long now) {
        if (!r.getEnabled() || r.getDeletedAt() != null) {
            return;
        }
        long first = Math.max(now - GRACE, r.getValidFrom());
        long early = ReminderCalendar.numbers(r.getEarlyMinutes()).stream().mapToLong(m -> m * MINUTE).max().orElse(0);
        List<LocalDate> dates = ReminderCalendar.dates(r, today(r, first), today(r, now + DAY + early),
                Integer.MAX_VALUE);
        if (dates.isEmpty()) {
            return;
        }
        List<LocalDate> known = occurrenceDao
                .selectList(new QueryWrapper<ReminderOccurrenceEntity>().eq("reminder_id", r.getId())
                        .ge("`date`", dates.get(0)))
                .stream().map(ReminderOccurrenceEntity::getDate).toList();
        for (LocalDate date : dates) {
            long plannedAt = ReminderCalendar.plannedAt(r, date);
            if (known.contains(date) || plannedAt < first || plannedAt - early > now + DAY) {
                continue;
            }
            try {
                occurrenceDao.insert(occurrence(r, date, now));
            } catch (DuplicateKeyException e) {
                // The console and the regular work can create the same date at the same time. One row is enough
            }
        }
    }

    /**
     * The pending rows, after closing and correcting those whose time has passed: an early reminder that was not
     * announced gives way to the next one, and a reminder that nobody confirmed is missed
     */
    private List<ReminderOccurrenceEntity> pending(Map<String, ReminderEntity> reminders, long now) {
        List<ReminderOccurrenceEntity> result = new ArrayList<>();
        for (ReminderOccurrenceEntity o : occurrences(reminders.values(), w -> w.eq("status", PENDING))) {
            Long nextAt = o.getNextAt();
            if (nextAt != null && nextAt < o.getPlannedAt()) {
                if (now >= o.getPlannedAt()) {
                    nextAt = o.getPlannedAt();
                } else if (nextAt < now - GRACE) {
                    nextAt = ReminderCalendar.nextPoint(reminders.get(o.getReminderId()), o.getPlannedAt(), now);
                }
            }
            long waitingSince = nextAt != null ? nextAt
                    : Math.max(o.getPlannedAt(), Objects.requireNonNullElse(o.getAnnouncedAt(), 0L));
            if (waitingSince < now - GRACE) {
                occurrenceDao.update(null,
                        pendingRow(o).set("status", MISSED).set("next_at", null).set("closed_at", now));
                continue;
            }
            if (!Objects.equals(nextAt, o.getNextAt())) {
                occurrenceDao.update(null, pendingRow(o).set("next_at", nextAt));
                o.setNextAt(nextAt);
            }
            result.add(o);
        }
        return result;
    }

    /** Changes a row only if nobody confirmed it or planned another announcement in the meantime */
    private static UpdateWrapper<ReminderOccurrenceEntity> pendingRow(ReminderOccurrenceEntity o) {
        UpdateWrapper<ReminderOccurrenceEntity> wrapper = new UpdateWrapper<ReminderOccurrenceEntity>()
                .eq("id", o.getId()).eq("status", PENDING);
        return o.getNextAt() == null ? wrapper.isNull("next_at") : wrapper.eq("next_at", o.getNextAt());
    }

    private static ReminderOccurrenceEntity occurrence(ReminderEntity r, LocalDate date, long now) {
        ReminderOccurrenceEntity o = new ReminderOccurrenceEntity();
        o.setReminderId(r.getId());
        o.setDate(date);
        o.setPlannedAt(ReminderCalendar.plannedAt(r, date));
        o.setStatus(PENDING);
        o.setNextAt(ReminderCalendar.nextPoint(r, o.getPlannedAt(), now));
        o.setAnnouncedTimes(0);
        return o;
    }

    // ---------- Helpers ----------

    private ReminderEntity owned(Long userId, String id) {
        ReminderEntity r = reminderDao.selectById(id);
        if (r == null || r.getDeletedAt() != null || !r.getUserId().equals(userId)) {
            throw new RenException(ErrorCode.REMINDER_NOT_EXIST);
        }
        return r;
    }

    private void checkDevice(Long userId, String macAddress) {
        DeviceEntity device = deviceService.getDeviceByMacAddress(macAddress);
        if (device == null || !Objects.equals(device.getUserId(), userId)) {
            throw new RenException(ErrorCode.DEVICE_NOT_EXIST);
        }
    }

    private List<ReminderEntity> reminders(Long userId, String macAddress) {
        return reminderDao.selectList(new QueryWrapper<ReminderEntity>().eq("user_id", userId)
                .eq(StringUtils.isNotBlank(macAddress), "mac_address", macAddress).isNull("deleted_at"));
    }

    /** The reminders that a device announces: those of its current owner, without paused ones */
    private Map<String, ReminderEntity> active(String macAddress) {
        DeviceEntity device = deviceService.getDeviceByMacAddress(macAddress);
        if (device == null || device.getUserId() == null) {
            return new HashMap<>();
        }
        return reminders(device.getUserId(), macAddress).stream().filter(ReminderEntity::getEnabled)
                .collect(Collectors.toMap(ReminderEntity::getId, Function.identity()));
    }

    private List<ReminderOccurrenceEntity> occurrences(Iterable<ReminderEntity> reminders,
            Function<QueryWrapper<ReminderOccurrenceEntity>, QueryWrapper<ReminderOccurrenceEntity>> filter) {
        List<String> ids = new ArrayList<>();
        reminders.forEach(r -> ids.add(r.getId()));
        if (ids.isEmpty()) {
            return List.of();
        }
        return occurrenceDao.selectList(
                filter.apply(new QueryWrapper<ReminderOccurrenceEntity>().in("reminder_id", ids)));
    }

    private static LocalDate today(ReminderEntity r, long now) {
        return Instant.ofEpochMilli(now).atZone(ReminderCalendar.zone(r)).toLocalDate();
    }

    private static List<LocalDate> nextDates(ReminderEntity r, long now) {
        LocalDate today = today(r, now);
        return ReminderCalendar.dates(r, today, LocalDate.MAX, 4).stream()
                .filter(d -> ReminderCalendar.plannedAt(r, d) > now).limit(3).toList();
    }

    private static void checkFuture(ReminderEntity r, long now) {
        if (nextDates(r, now).isEmpty()) {
            throw new RenException(ErrorCode.REMINDER_NO_DATE);
        }
    }

    /** Everything that decides when the reminder is announced for the first time */
    private static List<Object> schedule(ReminderEntity r) {
        List<Object> values = new ArrayList<>();
        values.add(r.getMacAddress().toLowerCase());
        values.add(r.getStartDate());
        values.add(r.getTime());
        values.add(r.getTimeZone());
        values.add(r.getRepeatUnit());
        values.add(r.getRepeatInterval());
        values.add(r.getRepeatDays());
        values.add(r.getEndDate());
        values.add(r.getEndCount());
        values.add(r.getEarlyMinutes());
        return values;
    }

    private static ReminderEntity toEntity(ReminderDTO dto) {
        ReminderEntity r = new ReminderEntity();
        r.setMacAddress(dto.getMacAddress());
        r.setKind(dto.getKind());
        r.setTitle(dto.getTitle().trim());
        r.setSay(StringUtils.trimToNull(dto.getSay()));
        r.setStartDate(dto.getStartDate());
        r.setTime(dto.getTime());
        try {
            r.setTimeZone(ZoneId.of(StringUtils.defaultIfBlank(dto.getTimeZone(), ZoneId.systemDefault().getId()))
                    .getId());
        } catch (DateTimeException e) {
            throw new RenException(ErrorCode.PARAM_VALIDATE_FAILED, "timeZone");
        }
        r.setRepeatUnit(dto.getRepeatUnit());
        r.setRepeatInterval(dto.getRepeatInterval());
        boolean repeats = !"none".equals(dto.getRepeatUnit());
        r.setRepeatDays("week".equals(dto.getRepeatUnit()) ? join(dto.getRepeatDays()) : null);
        r.setEndDate(repeats ? dto.getEndDate() : null);
        r.setEndCount(repeats ? dto.getEndCount() : null);
        r.setEarlyMinutes(join(dto.getEarlyMinutes()));
        r.setAgainMinutes(dto.getAgainMinutes());
        r.setAgainTimes(dto.getAgainTimes());
        return r;
    }

    private static String join(List<Integer> numbers) {
        return numbers == null || numbers.isEmpty() ? null
                : numbers.stream().distinct().sorted().map(String::valueOf).collect(Collectors.joining(","));
    }

    private static ReminderVO toVO(ReminderEntity r, long now) {
        ReminderVO vo = ConvertUtils.sourceToTarget(r, ReminderVO.class);
        vo.setRepeatDays(ReminderCalendar.numbers(r.getRepeatDays()));
        vo.setEarlyMinutes(ReminderCalendar.numbers(r.getEarlyMinutes()));
        vo.setNextDates(nextDates(r, now));
        return vo;
    }

    private static ReminderOccurrenceVO toVO(ReminderEntity r, ReminderOccurrenceEntity o, long now) {
        ReminderOccurrenceVO vo = new ReminderOccurrenceVO();
        vo.setId(o.getId());
        vo.setReminderId(r.getId());
        vo.setKind(r.getKind());
        vo.setTitle(r.getTitle());
        vo.setSay(r.getSay());
        vo.setDate(o.getDate());
        vo.setTime(r.getTime());
        vo.setStatus(o.getStatus());
        vo.setEarly(now < o.getPlannedAt());
        vo.setMinutesLeft((int) Math.round((o.getPlannedAt() - now) / (double) MINUTE));
        vo.setAnnouncedTimes(o.getAnnouncedTimes());
        return vo;
    }
}
