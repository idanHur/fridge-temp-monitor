import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { getOverview } from '../api/client'
import type { Level, Overview } from '../api/types'
import AttentionPanel from '../components/AttentionPanel'
import Icon from '../components/Icon'
import StatusList from '../components/StatusList'
import StatusSummary from '../components/StatusSummary'
import { LEVEL_LABEL, temperature, when } from '../format'

export default function OverviewPage() {
  const [data, setData] = useState<Overview>()
  const [error, setError] = useState('')
  const [selected, setSelected] = useState<Level | null>(null)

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
  const shown = selected ? data.fridges.filter((f) => f.level === selected) : data.fridges
  return (
    <>
      <p className="meta">Data up to {when(data.newest)} · Limit {temperature(data.settings.limit, unit)}</p>
      <StatusSummary levels={data.fridges.map((f) => f.level)} selected={selected} onSelect={setSelected} />
      <div className="columns">
        {!selected && <AttentionPanel items={data.attention} unit={unit} />}
        <StatusList fridges={shown} unit={unit} title={selected ? `${LEVEL_LABEL[selected]} fridges` : undefined} />
      </div>
    </>
  )
}
