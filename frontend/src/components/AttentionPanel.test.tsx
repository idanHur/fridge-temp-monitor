import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { expect, test } from 'vitest'
import type { AttentionItem } from '../api/types'
import AttentionPanel from './AttentionPanel'

const base = { start: null, end: null, value: null, fridge_id: null, branch: null, fridge: null, logger: null }

test('lists each problem with its fridge, a link and temperatures in the chosen unit', () => {
  const items: AttentionItem[] = [
    { ...base, fridge_id: 3, branch: 'Rishon', fridge: 'Cream cakes', kind: 'open_incident', start: '2026-09-14T06:15:00', end: '2026-09-14T06:45:00', value: 7.1 },
    { ...base, logger: 'TL-0231', kind: 'unassigned', value: 12 },
  ]

  render(<MemoryRouter><AttentionPanel items={items} unit="F" /></MemoryRouter>)

  const link = screen.getByRole('link', { name: /Rishon, Cream cakes/ })
  expect(link.getAttribute('href')).toBe('/fridges/3')
  expect(link.textContent).toContain('14/09 06:15')
  expect(link.textContent).toContain('44.8 °F')
  expect(screen.getByText(/TL-0231.*12 readings/)).toBeDefined()
})
