/** Turns the settings of a reminder into form fields and text. Dates are texts such as 2027-01-04 */

export const KINDS = ['chore', 'event', 'alarm'];
export const KIND_ICONS = { chore: 'el-icon-finished', event: 'el-icon-date', alarm: 'el-icon-alarm-clock' };
export const REPEATS = ['none', 'daily', 'weekdays', 'weekends', 'weekly', 'monthly', 'yearly', 'custom'];
export const EARLY_CHOICES = [5, 10, 30, 60, 1440];
export const MAX_EARLY_MINUTES = 14 * 24 * 60;
export const MAX_EARLY = 5;

/** What a new reminder starts with */
const DEFAULTS = {
  chore: { early: [10], again: true, againMinutes: 10, againTimes: 3 },
  event: { early: [30], again: true, againMinutes: 5, againTimes: 2 },
  alarm: { early: [], again: true, againMinutes: 5, againTimes: 3 },
};

export function kindDefaults(kind) {
  return { ...DEFAULTS[kind], early: [...DEFAULTS[kind].early] };
}

export function toIsoDate(date) {
  const two = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
}

/** Local midnight. new Date('2027-01-04') would be midnight in London */
export function fromIsoDate(text) {
  const [year, month, day] = text.split('-').map(Number);
  return new Date(year, month - 1, day);
}

export function newForm(macAddress, now = new Date()) {
  const start = new Date(now);
  if (now.getHours() >= 18) {
    start.setDate(start.getDate() + 1);
  }
  return {
    id: '',
    macAddress,
    kind: 'chore',
    title: '',
    say: '',
    startDate: toIsoDate(start),
    time: '18:00',
    timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    repeat: 'none',
    unit: 'week',
    interval: 1,
    days: [],
    end: '',
    endDate: '',
    endCount: 10,
    ...kindDefaults('chore'),
  };
}

function repeatOf({ repeatUnit, repeatInterval, repeatDays, startDate }) {
  if (repeatUnit === 'none') {
    return 'none';
  }
  if (repeatInterval !== 1) {
    return 'custom';
  }
  const days = (repeatDays || []).join(',');
  if (repeatUnit === 'week') {
    if (days === '1,2,3,4,5') return 'weekdays';
    if (days === '0,6') return 'weekends';
    return days === '' || days === String(fromIsoDate(startDate).getDay()) ? 'weekly' : 'custom';
  }
  return { day: 'daily', month: 'monthly', year: 'yearly' }[repeatUnit];
}

export function toForm(reminder) {
  const custom = reminder.repeatUnit !== 'none';
  return {
    id: reminder.id,
    macAddress: reminder.macAddress,
    kind: reminder.kind,
    title: reminder.title,
    say: reminder.say || '',
    startDate: reminder.startDate,
    time: reminder.time,
    timeZone: reminder.timeZone,
    repeat: repeatOf(reminder),
    unit: custom ? reminder.repeatUnit : 'week',
    interval: reminder.repeatInterval,
    days: [...(reminder.repeatDays || [])],
    end: reminder.endDate ? 'date' : reminder.endCount ? 'count' : '',
    endDate: reminder.endDate || '',
    endCount: reminder.endCount || 10,
    early: [...(reminder.earlyMinutes || [])],
    again: reminder.againTimes > 0,
    againMinutes: reminder.againMinutes,
    againTimes: reminder.againTimes || DEFAULTS[reminder.kind].againTimes,
  };
}

/** What the server stores */
export function toReminder(form) {
  const [repeatUnit, repeatDays] = {
    none: ['none', []],
    daily: ['day', []],
    weekdays: ['week', [1, 2, 3, 4, 5]],
    weekends: ['week', [0, 6]],
    weekly: ['week', []],
    monthly: ['month', []],
    yearly: ['year', []],
    custom: [form.unit, form.unit === 'week' ? [...form.days].sort() : []],
  }[form.repeat];
  const repeats = repeatUnit !== 'none';
  return {
    macAddress: form.macAddress,
    kind: form.kind,
    title: form.title.trim(),
    say: form.say.trim() || null,
    startDate: form.startDate,
    time: form.time,
    timeZone: form.timeZone,
    repeatUnit,
    repeatInterval: form.repeat === 'custom' ? Number(form.interval) : 1,
    repeatDays,
    endDate: repeats && form.end === 'date' && form.endDate ? form.endDate : null,
    endCount: repeats && form.end === 'count' ? Number(form.endCount) : null,
    earlyMinutes: [...form.early].sort((a, b) => a - b),
    againMinutes: Number(form.againMinutes),
    againTimes: form.again ? Number(form.againTimes) : 0,
  };
}

/** The first field with a value that the server would refuse, or '' */
export function invalidField(form) {
  const inRange = (value, min, max) => Number.isInteger(Number(value)) && value !== '' && value >= min && value <= max;
  if (!form.title.trim()) return 'title';
  if (!form.startDate) return 'startDate';
  if (!form.time) return 'time';
  if (form.repeat === 'custom' && !inRange(form.interval, 1, 99)) return 'interval';
  if (form.again && !inRange(form.againMinutes, 1, 120)) return 'againMinutes';
  if (form.again && !inRange(form.againTimes, 1, 20)) return 'againTimes';
  if (form.repeat !== 'none' && form.end === 'date' && !form.endDate) return 'endDate';
  if (form.repeat !== 'none' && form.end === 'count' && !inRange(form.endCount, 1, 999)) return 'endCount';
  return '';
}

/**
 * Text in the language of the console. The browser translates times, dates, and units, and t() everything else
 *
 * @param {(key: string, values?: object) => string} t translation function
 * @param {string} locale language of the console, such as zh_CN
 */
export function reminderText(t, locale) {
  const tag = locale.replace('_', '-');
  const format = (date, options) => new Intl.DateTimeFormat(tag, options).format(date);
  const list = (items) => new Intl.ListFormat(tag, { type: 'conjunction' }).format(items);
  const unit = (n, name) => new Intl.NumberFormat(tag, { style: 'unit', unit: name, unitDisplay: 'long' }).format(n);
  // August 1, 2027 is a Sunday
  const weekday = (day, style = 'long') => format(new Date(2027, 7, 1 + day), { weekday: style });

  const text = {
    weekday,
    time: (time, addMinutes = 0) => {
      const [hours, minutes] = time.split(':').map(Number);
      return format(new Date(2027, 0, 1, hours, minutes + addMinutes), { hour: 'numeric', minute: '2-digit' });
    },
    date: (date) => format(fromIsoDate(date), { weekday: 'short', month: 'short', day: 'numeric' }),
    longDate: (date) => format(fromIsoDate(date), { weekday: 'long', month: 'long', day: 'numeric' }),
    duration: (minutes) => {
      if (minutes % 1440 === 0) return unit(minutes / 1440, 'day');
      return minutes % 60 === 0 ? unit(minutes / 60, 'hour') : unit(minutes, 'minute');
    },
    /** The choices of the field "Repeat", with the day of the first date */
    repeatChoice: (repeat, startDate) => {
      const start = fromIsoDate(startDate);
      return t(`reminder.repeat.${repeat}`, {
        weekday: weekday(start.getDay()),
        day: start.getDate(),
        date: format(start, { month: 'long', day: 'numeric' }),
      });
    },
    rule: (reminder) => {
      const repeat = repeatOf(reminder);
      if (repeat === 'none') return text.date(reminder.startDate);
      if (repeat !== 'custom') return text.repeatChoice(repeat, reminder.startDate);
      const every = t('reminder.every', { time: unit(reminder.repeatInterval, reminder.repeatUnit) });
      if (reminder.repeatUnit !== 'week') return every;
      const days = reminder.repeatDays?.length ? reminder.repeatDays : [fromIsoDate(reminder.startDate).getDay()];
      const names = list(days.map((day) => weekday(day, 'short')));
      return reminder.repeatInterval === 1 ? names : `${every}: ${names}`;
    },
    early: (minutes) => (minutes?.length
      ? t('reminder.earlyBy', { times: list(minutes.map(text.duration)) })
      : t('reminder.noEarly')),
  };
  return text;
}
