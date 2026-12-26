/* eslint-disable test/no-import-node-test -- this zero-dependency gate intentionally uses Node's built-in runner */
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { parseDateTime } from './deviceTime.mjs'

// The real time is 2026-07-10 13:21:42Z, which is 2026-07-10 21:21:42 in Beijing
const REAL_INSTANT = 1783689702000
const LEGACY_TEXT = '2026-07-10 21:21:42'

test('parses both string and numeric timestamps', () => {
  // The backend sends a Long as a string through ToStringSerializer. Numbers are supported as well
  assert.equal(parseDateTime(String(REAL_INSTANT))?.getTime(), REAL_INSTANT)
  assert.equal(parseDateTime(REAL_INSTANT)?.getTime(), REAL_INSTANT)
})

test('stays on the real instant whatever the device time zone is', () => {
  const offsetMinutes = -new Date(REAL_INSTANT).getTimezoneOffset()

  // The old code parsed the wall-clock string without a time zone as local device time, so it was always off by the difference between +08 and the time zone of the device
  const legacyDeviation = new Date(LEGACY_TEXT.replace(' ', 'T')).getTime() - REAL_INSTANT
  assert.equal(legacyDeviation, (480 - offsetMinutes) * 60000)

  assert.equal(parseDateTime(String(REAL_INSTANT))?.getTime(), REAL_INSTANT)
})

test('rejects missing and malformed values', () => {
  assert.equal(parseDateTime(null), null)
  assert.equal(parseDateTime(undefined), null)
  assert.equal(parseDateTime(''), null)
  assert.equal(parseDateTime('   '), null)
  assert.equal(parseDateTime('not-a-timestamp'), null)
  assert.equal(parseDateTime(Number.NaN), null)
  assert.equal(parseDateTime(null, 'also bad'), null)
})

test('falls back to the legacy wall clock text when the timestamp is missing', () => {
  // Old servers send no timestamp, so this path is used. The result is the same as before the change (read as local device time)
  const fallback = parseDateTime(undefined, LEGACY_TEXT)
  assert.equal(fallback?.getTime(), new Date(LEGACY_TEXT.replace(' ', 'T')).getTime())

  // If there is a timestamp, it always comes first and the compatibility branch has no effect
  assert.equal(parseDateTime(String(REAL_INSTANT), LEGACY_TEXT)?.getTime(), REAL_INSTANT)
})

test('chat history pages read createdAtTimestamp and fall back to createdAt', () => {
  for (const page of ['../pages/chat-history/index.vue', '../pages/chat-history/detail.vue']) {
    const source = readFileSync(new URL(page, import.meta.url), 'utf8')

    assert.ok(source.includes('parseDateTime'), `${page} does not use parseDateTime`)
    assert.doesNotMatch(source, /chatTimeUtils/, `${page} still refers to the deleted chatTimeUtils`)
    assert.match(
      source,
      /formatTime\((\w+)\.createdAtTimestamp, \1\.createdAt\)/,
      `${page} does not pass createdAtTimestamp and the compatibility field to formatTime together`,
    )
    assert.doesNotMatch(source, /new Date\(\w+\.createdAt\)/, `${page} parses the wall-clock string in the local time zone again`)
  }
})

test('device page reads lastConnectedAtTimestamp through parseDateTime', () => {
  const source = readFileSync(new URL('../pages/device/index.vue', import.meta.url), 'utf8')

  assert.ok(source.includes('parseDateTime'), 'device/index.vue does not use parseDateTime')
  assert.doesNotMatch(source, /deviceTimeUtils/, 'device/index.vue still refers to the deleted deviceTimeUtils')
  assert.match(source, /formatTime\((\w+)\.lastConnectedAtTimestamp\)/, 'device/index.vue does not pass lastConnectedAtTimestamp')
})
