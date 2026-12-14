import type { Incident, Unit } from '../api/types'
import { temperature } from '../format'
import { duration } from '../history'
import IncidentList from './IncidentList'

/** Real incidents in full; brief spikes, often many, in one line. */
export default function ReportIncidents({ incidents, unit }: { incidents: Incident[]; unit: Unit }) {
  const spikes = incidents.filter((i) => i.kind === 'spike')
  const others = incidents.filter((i) => i.kind !== 'spike')
  if (!spikes.length) return <IncidentList incidents={others} unit={unit} />

  const longest = duration(Math.max(...spikes.map((i) => i.duration_minutes)))
  const highest = temperature(Math.max(...spikes.map((i) => i.peak)), unit)
  return (
    <>
      {others.length > 0 && <IncidentList incidents={others} unit={unit} />}
      <p>
        {spikes.length === 1
          ? '1 brief spike above the limit, possibly a door opening'
          : `${spikes.length} brief spikes above the limit, possibly door openings`}
        : longest {longest}, highest {highest}. The Excel file lists each one.
      </p>
    </>
  )
}
