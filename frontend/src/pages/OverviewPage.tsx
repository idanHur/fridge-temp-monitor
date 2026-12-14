import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { getOverview } from '../api/client'
import type { Overview } from '../api/types'
import AttentionPanel from '../components/AttentionPanel'
import StatusList from '../components/StatusList'
import { temperature, when } from '../format'

export default function OverviewPage() {
  const [data, setData] = useState<Overview>()
  const [error, setError] = useState('')

  useEffect(() => {
    getOverview().then(setData, (e: Error) => setError(e.message))
  }, [])

  if (error) return <p role="alert" className="error">{error}</p>
  if (!data) return <p role="status">Loading…</p>
  if (!data.newest) return <p>No data yet. <Link to="/upload">Upload the first files</Link>.</p>

  const unit = data.settings.display_unit
  return (
    <>
      <p>Data up to {when(data.newest)}. Limit {temperature(data.settings.limit, unit)}.</p>
      <AttentionPanel items={data.attention} unit={unit} />
      <StatusList fridges={data.fridges} unit={unit} />
    </>
  )
}
