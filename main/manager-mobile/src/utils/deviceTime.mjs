/**
 * The backend sends timestamps as strings. This accepts both strings and numbers, and falls back to the wall-clock string of the old API if there is none.
 *
 * @param {unknown} timestamp Timestamp in milliseconds
 * @param {unknown} [legacyText] `yyyy-MM-dd HH:mm:ss` from the old API
 * @returns {Date | null}
 */
export function parseDateTime(timestamp, legacyText) {
  const milliseconds = toMilliseconds(timestamp) ?? parseWallClock(legacyText)
  if (milliseconds === null)
    return null

  const date = new Date(milliseconds)
  return Number.isNaN(date.getTime()) ? null : date
}

function toMilliseconds(value) {
  if (typeof value === 'number')
    return Number.isFinite(value) ? value : null

  if (typeof value === 'string' && value.trim()) {
    const milliseconds = Number(value)
    return Number.isFinite(milliseconds) ? milliseconds : null
  }

  return null
}

function parseWallClock(text) {
  if (typeof text !== 'string' || !text.trim())
    return null

  const milliseconds = new Date(text.trim().replace(' ', 'T')).getTime()
  return Number.isNaN(milliseconds) ? null : milliseconds
}
