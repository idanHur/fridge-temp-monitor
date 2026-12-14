import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import StatusSummary from './StatusSummary'

test('counts fridges per status and filters by the one tapped', () => {
  const onSelect = vi.fn()
  render(<StatusSummary levels={['problem', 'ok', 'ok']} selected={null} onSelect={onSelect} />)
  expect(screen.getByRole('button', { name: '2 OK' })).toBeDefined()
  expect(screen.getByRole('button', { name: '0 No data' })).toBeDefined()

  fireEvent.click(screen.getByRole('button', { name: '1 Problem' }))

  expect(onSelect).toHaveBeenCalledWith('problem')
})
