import { Link } from 'react-router'
import type { AttentionItem, Level, Unit } from '../api/types'
import { issueText, LEVEL_LABEL } from '../format'

const LEVEL_OF: Record<string, Level> = {
  open_incident: 'problem',
  warming: 'warning',
  recent_incident: 'warning',
  unconfirmed: 'warning',
  gap: 'warning',
  unassigned: 'warning',
}

export default function AttentionPanel({ items, unit }: { items: AttentionItem[]; unit: Unit }) {
  return (
    <section aria-labelledby="attention">
      <h2 id="attention">Needs attention ({items.length})</h2>
      {items.length === 0 && <p>Nothing right now.</p>}
      <ul className="cards">
        {items.map((item, index) => {
          const level = LEVEL_OF[item.kind] ?? 'no_data'
          const content = (
            <>
              <span className={`badge ${level}`}>{LEVEL_LABEL[level]}</span>
              {item.fridge && <strong>{item.branch}, {item.fridge}</strong>}
              <span>{issueText(item, unit)}</span>
            </>
          )
          return (
            <li key={index}>
              {item.fridge_id === null ? (
                <div className="card">{content}</div>
              ) : (
                <Link className="card" to={`/fridges/${item.fridge_id}`}>{content}</Link>
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}
