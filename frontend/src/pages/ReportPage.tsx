import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'
import { getOverview, getReport } from '../api/client'
import type { FridgeSummary, Report } from '../api/types'
import ReportIncidents from '../components/ReportIncidents'
import { temperature, when } from '../format'

export default function ReportPage() {
  const [params, setParams] = useSearchParams()
  const [fridges, setFridges] = useState<FridgeSummary[]>([])
  const [report, setReport] = useState<Report>()
  const [error, setError] = useState('')
  const fridge = params.get('fridge') ?? ''
  const from = params.get('from') ?? ''
  const to = params.get('to') ?? ''

  const query = new URLSearchParams(
    Object.entries({ fridge_id: fridge, from, to }).filter(([, value]) => value),
  ).toString()

  useEffect(() => {
    getOverview().then((o) => setFridges(o.fridges), (e: Error) => setError(e.message))
  }, [])

  useEffect(() => {
    let current = true
    getReport(query).then(
      (r) => current && (setReport(r), setError('')),
      (e: Error) => current && setError(e.message),
    )
    return () => { current = false }
  }, [query])

  function set(name: string, value: string) {
    setParams((old) => {
      const next = new URLSearchParams(old)
      if (value) next.set(name, value)
      else next.delete(name)
      return next
    }, { replace: true })
  }

  const unit = report?.settings.display_unit ?? 'C'

  return (
    <>
      <h2>Temperature report</h2>
      <div className="controls">
        <label htmlFor="fridge">Fridge</label>
        <select id="fridge" value={fridge} onChange={(e) => set('fridge', e.target.value)}>
          <option value="">All fridges</option>
          {fridges.map((f) => <option key={f.id} value={f.id}>{f.branch}, {f.fridge}</option>)}
        </select>
        <label htmlFor="from">From date</label>
        <input id="from" type="date" value={from} onChange={(e) => set('from', e.target.value)} />
        <label htmlFor="to">To date</label>
        <input id="to" type="date" value={to} onChange={(e) => set('to', e.target.value)} />
        <button type="button" onClick={() => window.print()}>Print or save as PDF</button>
        <a className="download" href={`/api/report.xlsx?${query}`}>Download Excel</a>
        <a className="download" href={`/api/report.csv?${query}`}>Download CSV</a>
      </div>

      {error && <p role="alert" className="error">{error}</p>}
      {report && (
        <>
          <p>
            Periods above <strong>{temperature(report.settings.limit, unit)}</strong>,{' '}
            {from || 'from the first reading'} to {to || 'the latest reading'}.
          </p>
          {report.fridges.map((f) => (
            <section key={f.id} className="report-fridge">
              <h3>{f.branch}, {f.fridge}</h3>
              {f.covers ? (
                <>
                  <p>Data from {when(f.covers.start)} to {when(f.covers.end)}.</p>
                  <ReportIncidents incidents={f.incidents} unit={unit} />
                </>
              ) : (
                <p>No data for these dates.</p>
              )}
              {f.gaps.length > 0 && (
                <p>No data: {f.gaps.map((g) => `${when(g.start)} to ${when(g.end)}`).join('; ')}.</p>
              )}
              {f.failed.length > 0 && <p>Failed readings: {f.failed.map(when).join(', ')}.</p>}
            </section>
          ))}
        </>
      )}
    </>
  )
}
