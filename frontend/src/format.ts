import type { AttentionItem, Level, Unit } from './api/types'

export const LEVEL_LABEL: Record<Level, string> = {
  problem: 'Problem',
  warning: 'Check',
  no_data: 'No data',
  ok: 'OK',
}

export function temperature(celsius: number, unit: Unit) {
  const value = unit === 'F' ? (celsius * 9) / 5 + 32 : celsius
  return `${value.toFixed(1)} °${unit}`
}

// Times are local Israel time with no zone, so they are cut as text, never converted.
export function when(iso: string) {
  return `${iso.slice(8, 10)}/${iso.slice(5, 7)} ${iso.slice(11, 16)}`
}

type Issue = Pick<AttentionItem, 'kind' | 'start' | 'end' | 'value'> & { logger?: string | null }

export function issueText(item: Issue, unit: Unit): string {
  const start = item.start ? when(item.start) : ''
  const end = item.end ? when(item.end) : ''
  const value = item.value ?? 0
  const peak = temperature(value, unit)
  const rise = `${(unit === 'F' ? (value * 9) / 5 : value).toFixed(1)} °${unit}`
  switch (item.kind) {
    case 'open_incident':
      return `Still above the limit at the last download: from ${start} to at least ${end}, peak ${peak}`
    case 'recent_incident':
      return `Was above the limit from ${start} to ${end}, peak ${peak}`
    case 'unconfirmed':
      return `Unconfirmed high reading at ${start}: ${peak}`
    case 'warming':
      return `Slowly warming: up ${rise} in the last day`
    case 'gap':
      return `No data from ${start} to ${end}`
    case 'stale':
      return `Logger has not reported since ${start}`
    case 'no_logger':
      return 'No logger in this fridge'
    case 'no_data':
      return 'No readings yet'
    case 'old_data':
      return `The newest data is ${value} days old`
    case 'unassigned':
      return `${item.logger}: ${value} readings are not in any fridge`
    default:
      return item.kind
  }
}
