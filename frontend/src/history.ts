import type { Reading, Span, Unit } from './api/types'

// Times have no zone. Reading them as UTC and writing them back as UTC never shifts them.
export const timeValue = (iso: string) => Date.parse(`${iso.slice(0, 19)}Z`)

export function duration(minutes: number) {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (!hours) return `${rest} min`
  return rest ? `${hours} h ${rest} min` : `${hours} h`
}

export function chartPoints(readings: Reading[], gaps: Span[], unit: Unit) {
  const gapAfter = new Set(gaps.map((g) => timeValue(g.start)))
  return readings
    .filter((r) => r.celsius !== null)
    .flatMap((r) => {
      const t = timeValue(r.time)
      const celsius = r.celsius!
      const value = Math.round((unit === 'F' ? (celsius * 9) / 5 + 32 : celsius) * 100) / 100
      const point: { t: number; value: number | null } = { t, value }
      // An empty point makes the line stop instead of crossing the unknown time.
      return gapAfter.has(t) ? [point, { t: t + 1, value: null }] : [point]
    })
}

/** Whatever touches the last `days` days up to `last`. 0 means everything. */
export function lastDays<T extends Span>(items: T[], last: string, days: number): T[] {
  if (!days) return items
  const from = timeValue(last) - days * 24 * 60 * 60 * 1000
  return items.filter((item) => timeValue(item.end) >= from)
}
