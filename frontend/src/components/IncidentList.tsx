import type { Incident, Unit } from '../api/types'
import { temperature, when } from '../format'
import { duration } from '../history'

export default function IncidentList({ incidents, unit }: { incidents: Incident[]; unit: Unit }) {
  if (!incidents.length) return <p>No reading above the limit.</p>
  return (
    <ul className="cards">
      {incidents.map((i) => (
        <li key={i.start} className="card incident">
          <strong>{i.label}</strong>
          <span>{when(i.start)} to {when(i.end)}</span>
          <span>
            {i.at_least && 'at least '}{duration(i.duration_minutes)}, peak {temperature(i.peak, unit)}
          </span>
          {i.without_data_minutes > 0 && <small>Includes {duration(i.without_data_minutes)} with no data.</small>}
          {i.open && <small>Still above the limit when the data ends.</small>}
        </li>
      ))}
    </ul>
  )
}
