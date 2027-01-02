import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import en from '../src/i18n/en.js';
import {
  REPEATS, invalidField, kindDefaults, newForm, reminderText, toForm, toReminder,
} from '../src/utils/reminders.mjs';

const MAC = '02:00:00:00:00:01';
// Friday
const noon = new Date(2027, 0, 1, 12);
const t = (key, values = {}) => en[key].replace(/\{(\w+)\}/g, (_, name) => values[name]);
const text = reminderText(t, 'en');
const form = (changes = {}) => ({ ...newForm(MAC, noon), title: ' Brush teeth ', ...changes });

describe('reminder form', () => {
  it('starts with values that only need a title', () => {
    expect(invalidField(newForm(MAC, noon))).toBe('title');
    expect(invalidField(form())).toBe('');
    expect(toReminder(form())).toMatchObject({
      macAddress: MAC, kind: 'chore', title: 'Brush teeth', say: null, startDate: '2027-01-01', time: '18:00',
      repeatUnit: 'none', repeatInterval: 1, repeatDays: [], endDate: null, endCount: null,
      earlyMinutes: [10], againMinutes: 10, againTimes: 3,
    });
  });

  it('starts tomorrow in the evening, also at the end of a month', () => {
    expect(newForm(MAC, new Date(2027, 0, 31, 20)).startDate).toBe('2027-02-01');
  });

  it('keeps every kind of repetition when a saved reminder is opened again', () => {
    for (const repeat of REPEATS) {
      const reminder = toReminder(form({ repeat, interval: 2, days: [5, 1] }));
      const opened = toForm({ id: 'x', ...reminder });
      expect(opened.repeat).toBe(repeat);
      expect(toReminder(opened)).toEqual(reminder);
    }
  });

  it('keeps the settings of early and repeated reminders', () => {
    const reminder = toReminder(form({ early: [1440, 45], again: false, end: 'count', endCount: '7', repeat: 'daily' }));
    expect(reminder).toMatchObject({ earlyMinutes: [45, 1440], againTimes: 0, endCount: 7, endDate: null });
    const opened = toForm({ id: 'x', ...reminder });
    expect(opened).toMatchObject({ again: false, end: 'count', endCount: 7 });
    expect(toReminder(opened)).toEqual(reminder);
  });

  it('does not share the default values between reminders', () => {
    kindDefaults('chore').early.push(99);
    expect(kindDefaults('chore').early).toEqual([10]);
  });

  it('finds values that the server refuses', () => {
    expect(invalidField(form({ time: '' }))).toBe('time');
    expect(invalidField(form({ startDate: '' }))).toBe('startDate');
    expect(invalidField(form({ againMinutes: '' }))).toBe('againMinutes');
    expect(invalidField(form({ againTimes: '21' }))).toBe('againTimes');
    expect(invalidField(form({ again: false, againTimes: '21' }))).toBe('');
    expect(invalidField(form({ repeat: 'custom', interval: '1.5' }))).toBe('interval');
    expect(invalidField(form({ repeat: 'daily', end: 'date' }))).toBe('endDate');
    expect(invalidField(form({ end: 'date' }))).toBe('');
  });
});

describe('reminder text', () => {
  const rule = (changes) => text.rule(toReminder(form(changes)));

  it('says when a reminder comes', () => {
    expect(rule({})).toBe('Fri, Jan 1');
    expect(rule({ repeat: 'weekdays' })).toBe('Monday to Friday');
    expect(rule({ repeat: 'weekly' })).toBe('Weekly on Friday');
    expect(rule({ repeat: 'monthly' })).toBe('Monthly on day 1');
    expect(rule({ repeat: 'yearly' })).toBe('Yearly on January 1');
    expect(rule({ repeat: 'custom', days: [1, 3] })).toBe('Mon and Wed');
    expect(rule({ repeat: 'custom', days: [1, 3], interval: 2 })).toBe('Every 2 weeks: Mon and Wed');
    expect(rule({ repeat: 'custom', unit: 'day', interval: 3 })).toBe('Every 3 days');
  });

  it('says how early, and times after midnight', () => {
    expect(text.early([10, 60, 1440])).toBe('Early: 10 minutes, 1 hour, and 1 day before');
    expect(text.early([])).toBe('No early reminder');
    expect(text.time('23:50', 30)).toMatch(/12:20\sAM/);
  });

  it('works in every language of the console', () => {
    for (const locale of ['zh_CN', 'zh_TW', 'de', 'vi', 'pt_BR']) {
      expect(reminderText(t, locale).duration(30)).toMatch(/30/);
    }
    expect(reminderText(t, 'de').duration(1440)).toBe('1 Tag');
  });
});

it('every text that the page uses exists', () => {
  const files = ['../src/views/ReminderManagement.vue', '../src/components/ReminderDialog.vue'];
  for (const file of files) {
    const source = readFileSync(new URL(file, import.meta.url), 'utf8');
    for (const [, key] of source.matchAll(/\$t\(\s*["']([\w.]+)["']/g)) {
      expect(en, key).toHaveProperty([key]);
    }
  }
});
