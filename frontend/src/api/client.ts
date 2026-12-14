import type {
  AllSettings, FridgeDetail, ImportChoices, ImportResult, LoggerInfo, Move, MoveChange, Overview, Preview,
  Report, UploadRecord,
} from './types'

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, init)
  } catch {
    throw new Error('Cannot reach the server. Is it running?')
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : `Request failed (${response.status})`)
  }
  return response.json()
}

export const getOverview = () => request<Overview>('/api/fridges')

export const getFridge = (id: string) => request<FridgeDetail>(`/api/fridges/${id}`)

export const getReport = (query: string) => request<Report>(`/api/report?${query}`)

export const getLoggers = () => request<{ number: string }[]>('/api/loggers')

export function previewFile(file: File, logger?: string) {
  const body = new FormData()
  body.append('file', file)
  if (logger) body.append('logger', logger)
  return request<Preview>('/api/imports/preview', { method: 'POST', body })
}

export function importFile(file: File, { units, intervals, ...fields }: ImportChoices) {
  const body = new FormData()
  body.append('file', file)
  body.append('units', JSON.stringify(units))
  body.append('intervals', JSON.stringify(intervals))
  Object.entries(fields).forEach(([name, value]) => value && body.append(name, value))
  return request<ImportResult>('/api/imports', { method: 'POST', body })
}

function send<T>(method: string, url: string, body?: unknown) {
  return request<T>(url, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
}

const loggerUrl = (number: string) => `/api/loggers/${encodeURIComponent(number)}`

export const getLoggerInfos = () => request<LoggerInfo[]>('/api/loggers')
export const changeLogger = (number: string, change: Partial<LoggerInfo>) => send('PUT', loggerUrl(number), change)
export const getMoves = (number: string) => request<Move[]>(`${loggerUrl(number)}/moves`)
export const addMove = (number: string, move: MoveChange) => send('POST', `${loggerUrl(number)}/moves`, move)
export const editMove = (id: number, change: MoveChange) => send('PUT', `/api/moves/${id}`, change)
export const deleteMove = (id: number) => send('DELETE', `/api/moves/${id}`)
export const getUploads = () => request<UploadRecord[]>('/api/imports')
export const deleteUpload = (id: number) => send('DELETE', `/api/imports/${id}`)
export const getSettings = () => request<AllSettings>('/api/settings')
export const saveSettings = (change: Partial<AllSettings>) => send<AllSettings>('PUT', '/api/settings', change)
