import type { Level } from '../api/types'
import { LEVEL_LABEL } from '../format'
import Icon from './Icon'

const LEVELS: Level[] = ['problem', 'warning', 'no_data', 'ok']

/** How many fridges are in each state. Tapping one filters the list; tapping it again clears. */
export default function StatusSummary({ levels, selected, onSelect }: {
  levels: Level[]
  selected: Level | null
  onSelect: (level: Level | null) => void
}) {
  return (
    <div className="summary" role="group" aria-label="Filter fridges by status">
      {LEVELS.map((level) => {
        const count = levels.filter((l) => l === level).length
        return (
          <button
            key={level} type="button" className={`tile ${level}`} aria-pressed={selected === level}
            aria-label={`${count} ${LEVEL_LABEL[level]}`}
            onClick={() => onSelect(selected === level ? null : level)}
          >
            <Icon name={level} />
            <strong>{count}</strong>
            <span>{LEVEL_LABEL[level]}</span>
          </button>
        )
      })}
    </div>
  )
}
