import { Link } from 'react-router'
import type { FridgeSummary, Unit } from '../api/types'
import { LEVEL_LABEL, temperature, when } from '../format'

export default function StatusList({ fridges, unit }: { fridges: FridgeSummary[]; unit: Unit }) {
  return (
    <section aria-labelledby="fridges">
      <h2 id="fridges">All fridges ({fridges.length})</h2>
      <ul className="cards">
        {fridges.map((f) => (
          <li key={f.id}>
            <Link className="card" to={`/fridges/${f.id}`}>
              <span className={`badge ${f.level}`}>{LEVEL_LABEL[f.level]}</span>
              <strong>{f.branch}, {f.fridge}</strong>
              <span className="reading">
                {f.latest_celsius === null ? 'No reading' : temperature(f.latest_celsius, unit)}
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
