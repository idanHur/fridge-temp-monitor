import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import type { Move } from './api/types'
import LimitForm from './components/LimitForm'
import MoveHistory from './components/MoveHistory'
import UploadList from './components/UploadList'

const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const dialog = () => screen.getByRole('dialog').textContent

const moves: Move[] = [
  { id: 1, branch: 'Haifa', fridge: 'A', start: null, by_upload: true, readings: 4, replaced: [] },
  { id: 2, branch: 'Haifa', fridge: 'B', start: '2026-09-05T06:00:00', by_upload: false, readings: 2, replaced: [] },
]

test('says what deleting a move will change, and only deletes after confirming', () => {
  const onDelete = vi.fn()
  render(<MoveHistory moves={moves} fridges={[]} onDelete={onDelete} onEdit={vi.fn()} />)

  click('Delete move to Haifa, B')
  expect(dialog()).toMatch(/stayed in Haifa, A.*2 readings.*instead of Haifa, B/)
  click('Cancel')
  expect(onDelete).not.toHaveBeenCalled()

  click('Delete move to Haifa, B')
  click('Delete move')
  expect(onDelete).toHaveBeenCalledWith(2)

  click('Delete move to Haifa, A')
  expect(dialog()).toContain('4 readings will not be in any fridge')
})

test('says which logger comes back when a replacement is deleted', () => {
  const replacement = [moves[0], { ...moves[1], replaced: ['TL-1'] }]
  render(<MoveHistory moves={replacement} fridges={[]} onDelete={vi.fn()} onEdit={vi.fn()} />)

  click('Delete move to Haifa, B')

  expect(dialog()).toContain('TL-1 goes back into Haifa, B')
})

test('asks before changing the limit, typed in °F and saved in °C', () => {
  const onSave = vi.fn()
  render(<LimitForm limit={5} unit="F" onSave={onSave} />)
  const input = screen.getByLabelText<HTMLInputElement>('Temperature limit (°F)')
  expect(input.value).toBe('41')

  fireEvent.change(input, { target: { value: '39.2' } })
  click('Save limit')
  expect(dialog()).toContain('from 41.0 °F to 39.2 °F')
  expect(onSave).not.toHaveBeenCalled()

  click('Change limit')
  expect(onSave).toHaveBeenCalledWith(4)
})

test('asks before deleting an upload', () => {
  const onDelete = vi.fn()
  const item = { logger: 'TL-1', branch: 'Haifa', fridge: 'A', first_time: '2026-09-01T06:00:00', last_time: '2026-09-01T07:00:00', rows: 5 }
  render(<UploadList imports={[{ id: 7, filename: 'TL-1.csv', uploaded_at: '2026-09-02T10:00:00', items: [item] }]} onDelete={onDelete} />)

  click('Delete upload TL-1.csv')
  expect(onDelete).not.toHaveBeenCalled()
  click('Delete upload')

  expect(onDelete).toHaveBeenCalledWith(7)
})
