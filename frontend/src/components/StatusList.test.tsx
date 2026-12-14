import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { expect, test } from 'vitest'
import StatusList from './StatusList'

test('says the status in words next to the latest temperature', () => {
  const fridge = { id: 1, branch: 'Haifa', fridge: 'Dairy', logger: 'TL-0231', level: 'problem' as const, latest_celsius: 7.1, last_time: '2026-09-14T06:45:00' }

  render(<MemoryRouter><StatusList fridges={[fridge]} unit="C" /></MemoryRouter>)

  const link = screen.getByRole('link')
  expect(link.textContent).toContain('Problem')
  expect(link.textContent).toContain('7.1 °C')
})
