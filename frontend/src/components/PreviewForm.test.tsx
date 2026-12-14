import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import type { LoggerPreview, Preview } from '../api/types'
import PreviewForm from './PreviewForm'

const logger: LoggerPreview = {
  number: 'TL-0513', known: false, rows: 2, failed: 0,
  first: '2026-09-14T06:00:00', last: '2026-09-14T06:15:00',
  unit: 'F', suggested_unit: 'F', interval_minutes: 15, current: null, fridges: [],
}
const preview = (changes: Partial<LoggerPreview> = {}): Preview => ({
  kind: 'logger', columns: {}, rejected: [], rejected_count: 0, already_uploaded: null,
  loggers: [{ ...logger, ...changes }],
})
const fridges = [{ branch: 'Haifa', fridge: 'Dairy', logger: 'TL-0512' }]

function show(data: Preview) {
  const onImport = vi.fn()
  render(<PreviewForm preview={data} fridges={fridges} loggers={[]} onLookup={vi.fn()} onImport={onImport} />)
  return onImport
}

const type = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } })

test('asks about Fahrenheit and sends what the user typed', () => {
  const onImport = show(preview())
  expect(screen.getByText(/look like Fahrenheit/)).toBeDefined()

  type('Branch', 'Haifa')
  type('Fridge', 'Dairy')
  expect(screen.getByText(/TL-0513 will replace TL-0512/)).toBeDefined()
  fireEvent.click(screen.getByRole('button', { name: 'Import' }))

  expect(onImport).toHaveBeenCalledWith({
    logger: 'TL-0513', branch: 'Haifa', fridge: 'Dairy',
    units: { 'TL-0513': 'F' }, intervals: { 'TL-0513': 15 },
  })
})

test('asks when the logger moved if it is now in a different fridge', () => {
  const onImport = show(preview({ known: true, current: { branch: 'Haifa', fridge: 'Walk-in' } }))

  type('Fridge', 'Display')
  expect(screen.getByLabelText<HTMLInputElement>('Moved on').value).toBe('2026-09-14T06:00')
  fireEvent.click(screen.getByRole('button', { name: 'Import' }))

  expect(onImport.mock.calls[0][0].moved_at).toBe('2026-09-14T06:00')
})
