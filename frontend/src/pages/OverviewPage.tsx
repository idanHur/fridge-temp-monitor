import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { getOverview } from '../api/client'
import type { Level, Overview } from '../api/types'
import AttentionPanel from '../components/AttentionPanel'
import FridgeFilters, { matching, type Filters } from '../components/FridgeFilters'
import Icon from '../components/Icon'
import StatusList from '../components/StatusList'
import StatusSummary from '../components/StatusSummary'
import { LEVEL_LABEL, temperature, when } from '../format'

export default function OverviewPage() {
  const [data, setData] = useState<Overview>()
  const [error, setError] = useState('')
  // Kept in the address, so the filters are still there after looking at a fridge.
  const [params, setParams] = useSearchParams()

  useEffect(() => {
    getOverview().then(setData, (e: Error) => setError(e.message))
  }, [])

  if (error) return <p role="alert" className="error">{error}</p>
  if (!data) return <p role="status" className="loading">Loading…</p>
  if (!data.newest) {
    return (
      <div className="empty">
        <Icon name="upload" />
        <h2>No data yet</h2>
        <p>Upload this week’s logger files to see how every fridge is doing.</p>
        <Link className="button" to="/upload">Upload files</Link>
      </div>
    )
  }

  const unit = data.settings.display_unit
  const filters: Filters = {
    search: params.get('search') ?? '',
    branch: params.get('branch') ?? '',
    type: params.get('type') ?? '',
  }
  const selected = params.get('status') as Level | null
  const show = (next: Filters, status: Level | null) => {
    const values = Object.entries({ ...next, status }).filter((entry): entry is [string, string] => Boolean(entry[1]))
    setParams(Object.fromEntries(values), { replace: true })
  }

  const found = matching(data.fridges, filters)
  const shown = selected ? found.filter((f) => f.level === selected) : found
  const filtered = found.length < data.fridges.length
  const attention = filtered
    ? data.attention.filter((item) => found.some((f) => f.id === item.fridge_id))
    : data.attention
  return (
    <>
      <p className="meta">Data up to {when(data.newest)} · Limit {temperature(data.settings.limit, unit)}</p>
      <FridgeFilters fridges={data.fridges} value={filters} onChange={(next) => show(next, selected)} />
      <StatusSummary levels={found.map((f) => f.level)} selected={selected} onSelect={(level) => show(filters, level)} />
      <div className="columns">
        {!selected && <AttentionPanel items={attention} unit={unit} />}
        <StatusList
          fridges={shown} unit={unit}
          title={selected ? `${LEVEL_LABEL[selected]} fridges` : filtered ? 'Matching fridges' : undefined}
        />
      </div>
    </>
  )
}
