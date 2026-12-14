import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { expect, test } from 'vitest'
import type { AttentionItem } from '../api/types'
import AttentionPanel from './AttentionPanel'

const base = { start: null, end: null, value: null, fridge_id: null, branch: null, fridge: null, logger: null }
const cream = { ...base, fridge_id: 3, branch: 'Rishon', fridge: 'Cream cakes' }

test('shows one expandable card per fridge with all its issues and a link', () => {
  const items: AttentionItem[] = [
    { ...cream, kind: 'open_incident', start: '2026-09-14T06:15:00', end: '2026-09-14T06:45:00', value: 7.1 },
    { ...cream, kind: 'stale', start: '2026-09-14T06:45:00' },
    { ...base, logger: 'TL-0231', kind: 'unassigned', value: 12 },
  ]

  const { container } = render(<MemoryRouter><AttentionPanel items={items} unit="F" /></MemoryRouter>)

  expect(screen.getByRole('heading', { name: 'Needs attention (2)' })).toBeDefined()
  const [card] = container.querySelectorAll('details')
  expect(container.querySelectorAll('details')).toHaveLength(1)
  expect(card.querySelector('summary')!.textContent).toMatch(/Problem.*Rishon, Cream cakes.*\+1 more/)
  expect(card.textContent).toContain('44.8 °F')
  expect(card.textContent).toContain('Logger has not reported')
  expect(screen.getByRole('link', { name: 'Open fridge page' }).getAttribute('href')).toBe('/fridges/3')
  expect(screen.getByRole('link', { name: /TL-0231.*12 readings/ }).getAttribute('href')).toBe('/loggers/TL-0231')
})
