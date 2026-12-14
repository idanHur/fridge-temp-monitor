import type { FridgeSummary } from '../api/types'

export interface Filters {
  search: string
  branch: string
  type: string
}

/** A fridge's type is its name without the number: "Display 2" is a "Display". */
const typeOf = (name: string) => name.replace(/\s*\d+$/, '') || name

const unique = (values: string[]) =>
  [...new Map(values.map((v) => [v.toLowerCase(), v])).values()].sort((a, b) => a.localeCompare(b))

export function matching(fridges: FridgeSummary[], { search, branch, type }: Filters) {
  const words = search.toLowerCase().split(/\s+/).filter(Boolean)
  return fridges.filter((f) => {
    const text = `${f.branch} ${f.fridge} ${f.logger ?? ''}`.toLowerCase()
    return (
      words.every((word) => text.includes(word)) &&
      (!branch || f.branch === branch) &&
      (!type || typeOf(f.fridge).toLowerCase() === type.toLowerCase())
    )
  })
}

export default function FridgeFilters({ fridges, value, onChange }: {
  fridges: FridgeSummary[]
  value: Filters
  onChange: (value: Filters) => void
}) {
  const active = Boolean(value.search || value.branch || value.type)
  return (
    <div className="filters" role="search">
      <input
        type="search" aria-label="Search fridges" placeholder="Search branch, fridge or logger"
        value={value.search} onChange={(e) => onChange({ ...value, search: e.target.value })}
      />
      <select aria-label="Branch" value={value.branch} onChange={(e) => onChange({ ...value, branch: e.target.value })}>
        <option value="">All branches</option>
        {unique(fridges.map((f) => f.branch)).map((b) => <option key={b}>{b}</option>)}
      </select>
      <select aria-label="Type" value={value.type} onChange={(e) => onChange({ ...value, type: e.target.value })}>
        <option value="">All types</option>
        {unique(fridges.map((f) => typeOf(f.fridge))).map((t) => <option key={t}>{t}</option>)}
      </select>
      {active && (
        <button type="button" className="secondary" onClick={() => onChange({ search: '', branch: '', type: '' })}>
          Clear filters
        </button>
      )}
    </div>
  )
}
