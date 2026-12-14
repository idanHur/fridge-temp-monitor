import { Link } from 'react-router'
import type { FridgeSummary, Unit } from '../api/types'
import { LEVEL_LABEL, temperature, when } from '../format'

export default function StatusList({ fridges, unit, title = 'All fridges' }: {
  fridges: FridgeSummary[]
  unit: Unit
  title?: string
}) {
  return (
    <section aria-labelledby="fridges">
      <h2 id="fridges">{title} ({fridges.length})</h2>
      {fridges.length === 0 && <p className="muted">No fridges here.</p>}
      <ul className="cards grid">
        {fridges.map((f) => (
          <li key={f.id}>
            <Link className={`card fridge ${f.level}`} to={`/fridges/${f.id}`}>
              <span className="branch">{f.branch}</span>
              <span className={`badge ${f.level}`}>{LEVEL_LABEL[f.level]}</span>
              <strong>{f.fridge}</strong>
              <span className="reading">
                {f.latest_celsius === null ? '–' : temperature(f.latest_celsius, unit)}
              </span>
              <small>
                {f.logger ?? 'No logger'}
                {f.last_time && `, last reading ${when(f.last_time)}`}
              </small>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}
