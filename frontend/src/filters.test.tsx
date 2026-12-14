import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { beforeEach, expect, test, vi } from 'vitest'
import OverviewPage from './pages/OverviewPage'

const fridge = (id: number, branch: string, name: string, logger: string) =>
  ({ id, branch, fridge: name, logger, level: 'ok', latest_celsius: 3, last_time: null })

const overview = {
  newest: '2026-09-17T06:00:00',
  settings: { limit: 5, display_unit: 'C' },
  fridges: [
    fridge(1, 'Haifa', 'Dairy', 'TL-1'),
    fridge(2, 'Haifa', 'Walk-in', 'TL-2'),
    fridge(3, 'Tel Aviv', 'Display 2', 'TL-3'),
  ],
  attention: [
    { fridge_id: 3, branch: 'Tel Aviv', fridge: 'Display 2', logger: 'TL-3', kind: 'warming', start: null, end: null, value: 1 },
  ],
}

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(overview))))
})

const shown = () => screen.queryAllByRole('link')
  .filter((a) => a.classList.contains('fridge'))
  .map((a) => `${a.querySelector('.branch')!.textContent} ${a.querySelector('strong')!.textContent}`)
const set = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })

async function open() {
  render(<MemoryRouter><OverviewPage /></MemoryRouter>)
  await screen.findByLabelText('Search fridges')
}

test('searches by branch, fridge or logger number', async () => {
  await open()

  set('Search fridges', 'haifa walk')
  expect(shown()).toEqual(['Haifa Walk-in'])
  set('Search fridges', 'tl-3')
  expect(shown()).toEqual(['Tel Aviv Display 2'])
})

test('narrows the fridges and what needs attention by branch and type', async () => {
  await open()

  set('Branch', 'Haifa')
  expect(shown()).toEqual(['Haifa Dairy', 'Haifa Walk-in'])
  expect(screen.getByRole('heading', { name: 'Needs attention (0)' })).toBeDefined()

  set('Branch', '')
  set('Type', 'Display')
  expect(shown()).toEqual(['Tel Aviv Display 2'])
  expect(screen.getByRole('heading', { name: 'Needs attention (1)' })).toBeDefined()

  fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
  expect(shown()).toHaveLength(3)
})
