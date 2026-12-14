import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router'
import { getFridge } from '../api/client'
import type { FridgeDetail } from '../api/types'
import Icon from '../components/Icon'
import IncidentList from '../components/IncidentList'
import LoggerSection from '../components/LoggerSection'
import TempChart from '../components/TempChart'
import { issueText, LEVEL_LABEL, temperature, when } from '../format'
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
  const latest = data.readings.findLast((r) => r.celsius !== null)?.celsius ?? undefined
  const readings = recent(data.readings.map((r) => ({ ...r, start: r.time, end: r.time })))

  return (
    <>
      <Link className="back" to="/"><Icon name="back" />All fridges</Link>
      <section className={`hero ${data.level}`}>
        <span className="branch">{data.branch}</span>
        <span className={`badge ${data.level}`}>{LEVEL_LABEL[data.level]}</span>
        <h2>{data.fridge}</h2>
        <p className="big">{latest === undefined ? '–' : temperature(latest, unit)}</p>
        <p className="muted">{data.logger ?? 'No logger'}{last && `, last reading ${when(last)}`}</p>
        {data.issues.length > 0 && (
          <ul>{data.issues.map((issue, i) => <li key={i}>{issueText(issue, unit)}</li>)}</ul>
        )}
      </section>

      <fieldset className="segmented">
        <legend>Show</legend>
        {[[7, '7 days'], [30, '30 days'], [0, 'All']].map(([value, text]) => (
          <label key={value}>
            <input type="radio" name="days" checked={days === value} onChange={() => setDays(Number(value))} />
            <span>{text}</span>
          </label>
        ))}
      </fieldset>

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
