export type Unit = 'C' | 'F'
export type Level = 'problem' | 'warning' | 'no_data' | 'ok'

export interface Settings {
  limit: number // always °C
  display_unit: Unit
}

export interface FridgeSummary {
  id: number
  branch: string
  fridge: string
  logger: string | null
  level: Level
  latest_celsius: number | null
  last_time: string | null
}

export interface AttentionItem {
  fridge_id: number | null
  branch: string | null
  fridge: string | null
  logger: string | null
  kind: string
  start: string | null
  end: string | null
  value: number | null
}

export interface Overview {
  newest: string | null
  settings: Settings
  attention: AttentionItem[]
  fridges: FridgeSummary[]
}

export interface LoggerPreview {
  number: string | null
  known: boolean
  rows: number
  failed: number
  first: string
  last: string
  unit: Unit
  suggested_unit: Unit
  interval_minutes: number
  current: { branch: string; fridge: string } | null
  fridges: { branch: string; fridge: string; is_new: boolean }[]
}

export interface Preview {
  kind: 'logger' | 'sheet'
  columns: Record<string, string>
  rejected: { line: number; reason: string }[]
  rejected_count: number
  already_uploaded: string | null
  loggers: LoggerPreview[]
}

export interface ImportChoices {
  logger?: string
  branch?: string
  fridge?: string
  moved_at?: string
  units: Record<string, Unit>
  intervals: Record<string, number>
}

export interface ImportResult {
  import: { id: number; items: { rows: number }[] }
  issues: AttentionItem[]
}

export interface Reading {
  time: string
  celsius: number | null
}

export interface Span {
  start: string
  end: string
}

export interface Incident extends Span {
  kind: string
  label: string
  duration_minutes: number
  peak: number
  at_least: boolean
  open: boolean
  without_data_minutes: number
}

export interface FridgeDetail {
  id: number
  branch: string
  fridge: string
  logger: string | null
  level: Level
  issues: Pick<AttentionItem, 'kind' | 'start' | 'end' | 'value'>[]
  last_time: string | null
  settings: Settings
  readings: Reading[]
  incidents: Incident[]
  gaps: Span[]
}

export interface Report {
  settings: Settings
  fridges: {
    id: number
    branch: string
    fridge: string
    covers: Span | null
    failed: string[]
    incidents: Incident[]
    gaps: Span[]
  }[]
}
