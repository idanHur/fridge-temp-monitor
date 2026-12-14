import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Incident } from '../api/types'
import ReportIncidents from './ReportIncidents'

const found = (kind: string, day: number, peak: number): Incident => ({
  kind, label: kind, start: `2026-09-${day}T06:00:00`, end: `2026-09-${day}T06:15:00`, peak,
  duration_minutes: 15, at_least: false, open: false, without_data_minutes: 0,
})

test('sums up brief spikes in one line and still lists real incidents', () => {
  const incidents = [found('spike', 10, 7.2), found('incident', 11, 6.1), found('spike', 12, 8.0)]

  const { container } = render(<ReportIncidents incidents={incidents} unit="C" />)

  expect(container.querySelectorAll('li')).toHaveLength(1)
  expect(container.textContent).toContain('2 brief spikes above the limit, possibly door openings')
  expect(container.textContent).toContain('longest 15 min, highest 8.0 °C')
})

test('never says nothing was above the limit when there were only spikes', () => {
  const { container } = render(<ReportIncidents incidents={[found('spike', 10, 7.2)]} unit="C" />)

  expect(container.textContent).toContain('1 brief spike above the limit, possibly a door opening')
  expect(container.textContent).not.toContain('No reading above the limit')
})
