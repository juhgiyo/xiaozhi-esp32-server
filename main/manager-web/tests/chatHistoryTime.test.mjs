import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { parseLegacyDate } from '@/utils/deviceTime.mjs'

const LEGACY_TEXT = '2026-07-10 21:21:42'

describe('Timestamps in ChatHistoryDialog', () => {
  const source = readFileSync(resolve(process.cwd(), 'src/components/ChatHistoryDialog.vue'), 'utf8')

  it('the session list and the message separators both use timestampOf', () => {
    expect(source).toContain('this.formatTime(this.timestampOf(session))')
    expect(source).toContain('parseTimestamp(record.createdAtTimestamp)')
  })

  it('the first separator uses the first message, not the last', () => {
    expect(source).toContain('this.timestampOf(this.messages[0])')
    expect(source).not.toContain('this.messages[this.messages.length - 1]')
  })

  it('without a timestamp, falls back to the old wall-clock field, for servers that are not upgraded', () => {
    expect(source).toContain('parseLegacyDate(record.createdAt)')

    // The fallback parses the time in the time zone of the browser, the same as before the change
    expect(parseLegacyDate(LEGACY_TEXT)).toBe(new Date(LEGACY_TEXT).getTime())
  })
})
