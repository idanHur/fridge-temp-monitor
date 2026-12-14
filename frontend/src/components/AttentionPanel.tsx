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

const level = (item: AttentionItem): Level => LEVEL_OF[item.kind] ?? 'no_data'

const Badge = ({ item }: { item: AttentionItem }) => (
  <span className={`badge ${level(item)}`}>{LEVEL_LABEL[level(item)]}</span>
)

/** One group per fridge, in the order given (worst first). */
function byFridge(items: AttentionItem[]) {
  const groups = new Map<number | string, AttentionItem[]>()
  items.forEach((item, index) => {
    const key = item.fridge_id ?? `general-${index}`
    groups.set(key, [...(groups.get(key) ?? []), item])
  })
  return [...groups.entries()]
}

export default function AttentionPanel({ items, unit }: { items: AttentionItem[]; unit: Unit }) {
  const groups = byFridge(items)
  return (
    <section aria-labelledby="attention">
      <h2 id="attention">Needs attention ({groups.length})</h2>
      {groups.length === 0 && <p>Nothing right now.</p>}
      <ul className="cards">
        {groups.map(([key, issues]) => {
          const [worst] = issues
          return (
            <li key={key}>
              {worst.fridge_id === null && worst.logger ? (
                <Link className={`card accent ${level(worst)}`} to={`/loggers/${encodeURIComponent(worst.logger)}`}>
                  <Badge item={worst} />
                  <span>{issueText(worst, unit)}</span>
                </Link>
              ) : worst.fridge_id === null ? (
                <div className={`card accent ${level(worst)}`}>
                  <Badge item={worst} />
                  <span>{issueText(worst, unit)}</span>
                </div>
              ) : (
                <details className={`expand ${level(worst)}`}>
                  <summary className="card">
                    <Badge item={worst} />
                    <strong>{worst.branch}, {worst.fridge}</strong>
                    <small>
                      {issueText(worst, unit)}
                      {issues.length > 1 && ` (+${issues.length - 1} more)`}
                    </small>
                  </summary>
                  <ul>
                    {issues.map((issue, i) => (
                      <li key={i}><Badge item={issue} /> {issueText(issue, unit)}</li>
                    ))}
                  </ul>
                  <Link to={`/fridges/${worst.fridge_id}`}>Open fridge page</Link>
                </details>
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}
