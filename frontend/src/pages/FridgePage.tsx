import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router'
import { getFridge } from '../api/client'
import type { FridgeDetail } from '../api/types'
import IncidentList from '../components/IncidentList'
import LoggerSection from '../components/LoggerSection'
import TempChart from '../components/TempChart'
import { issueText, LEVEL_LABEL, when } from '../format'
import { lastDays } from '../history'

export default function FridgePage() {
  const { id = '' } = useParams()
  const [data, setData] = useState<FridgeDetail>()
  const [error, setError] = useState('')
  const [days, setDays] = useState(7)

  useEffect(() => {
    getFridge(id).then(setData, (e: Error) => setError(e.message))
  }, [id])

  if (error) return <p role="alert" className="error">{error}</p>
  if (!data) return <p role="status">Loading…</p>

  const unit = data.settings.display_unit
  // "Last days" are counted back from this fridge's newest reading.
  const last = data.last_time
  const recent = <T extends { start: string; end: string }>(items: T[]) =>
    last ? lastDays(items, last, days) : items
  const gaps = recent(data.gaps)
  const readings = recent(data.readings.map((r) => ({ ...r, start: r.time, end: r.time })))

  return (
    <>
      <h2>{data.branch}, {data.fridge}</h2>
      <p>
        <span className={`badge ${data.level}`}>{LEVEL_LABEL[data.level]}</span>{' '}
        {data.logger ?? 'No logger'}{last && `, last reading ${when(last)}`}
      </p>
      {data.issues.length > 0 && (
        <ul>{data.issues.map((issue, i) => <li key={i}>{issueText(issue, unit)}</li>)}</ul>
      )}

      <label htmlFor="days">Show</label>
      <select id="days" value={days} onChange={(e) => setDays(Number(e.target.value))}>
        <option value={7}>Last 7 days of data</option>
        <option value={30}>Last 30 days of data</option>
        <option value={0}>Everything</option>
      </select>

      <TempChart readings={readings} gaps={gaps} limit={data.settings.limit} unit={unit} />

      <h3>Above the limit</h3>
      <IncidentList incidents={recent(data.incidents)} unit={unit} />

      {gaps.length > 0 && (
        <>
          <h3>No data</h3>
          <ul>{gaps.map((g) => <li key={g.start}>{when(g.start)} to {when(g.end)}</li>)}</ul>
        </>
      )}

      <LoggerSection fridge={data} />
      <p><Link to={`/report?fridge=${data.id}`}>Inspector report for this fridge</Link></p>
    </>
  )
}
