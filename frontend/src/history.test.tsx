import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Incident } from './api/types'
import IncidentList from './components/IncidentList'
import { chartPoints, duration, lastDays } from './history'

const at = (clock: string) => `2026-09-14T${clock}:00`

test('says how long, and "at least" when the end was not seen', () => {
  const incident: Incident = {
    kind: 'incident', label: 'Above limit', start: at('06:15'), end: at('08:30'), peak: 7.1,
    duration_minutes: 135, at_least: true, open: true, without_data_minutes: 0,
  }

  render(<IncidentList incidents={[incident]} unit="C" />)

  expect(screen.getByRole('listitem').textContent).toMatch(/at least 2 h 15 min.*7\.1 °C/)
  expect(duration(45)).toBe('45 min')
})

test('breaks the chart line across a gap instead of drawing through it', () => {
  const readings = [{ time: at('06:00'), celsius: 4 }, { time: at('09:00'), celsius: 5 }]

  const points = chartPoints(readings, [{ start: at('06:00'), end: at('09:00') }], 'C')

  expect(points.map((p) => p.value)).toEqual([4, null, 5])
})

test('keeps only what touches the last days of data', () => {
  const items = [{ start: '2026-09-01T06:00:00', end: '2026-09-01T07:00:00' }, { start: at('06:00'), end: at('07:00') }]

  expect(lastDays(items, at('07:00'), 7)).toEqual([items[1]])
})
