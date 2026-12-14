import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import App from './App'

test('opens on the overview and invites a first upload', async () => {
  const empty = { newest: null, fridges: [], attention: [], settings: { limit: 5, display_unit: 'C' } }
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(empty))))

  render(<App />)

  expect(screen.getByRole('heading', { name: 'Fridge monitor' })).toBeDefined()
  expect(await screen.findByText(/No data yet/)).toBeDefined()
})
