import type { FridgeDetail, ImportChoices, ImportResult, Overview, Preview, Report } from './types'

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
