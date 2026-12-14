import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { getLoggerInfos, getSettings, saveSettings } from '../api/client'
import type { AllSettings, LoggerInfo } from '../api/types'
import LimitForm from '../components/LimitForm'

function IntervalForm({ minutes, onSave }: { minutes: number; onSave: (minutes: number) => void }) {
  const [value, setValue] = useState(minutes)
  function submit(event: FormEvent) {
    event.preventDefault()
    onSave(value)
  }
  return (
    <form onSubmit={submit}>
      <label htmlFor="default-interval">Default minutes between readings (new loggers)</label>
      <input id="default-interval" type="number" min={1} max={1440} required value={value || ''} onChange={(e) => setValue(Number(e.target.value))} />
      <button type="submit">Save default</button>
    </form>
  )
}

export default function SettingsPage() {
  const [settings, setSettings] = useState<AllSettings>()
  const [loggers, setLoggers] = useState<LoggerInfo[]>([])
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    getSettings().then(setSettings, (e: Error) => setError(e.message))
    getLoggerInfos().then(setLoggers, (e: Error) => setError(e.message))
  }, [])

  function save(change: Partial<AllSettings>) {
    setMessage('')
    setError('')
    saveSettings(change).then(
      (saved) => { setSettings(saved); setMessage('Saved.') },
      (e: Error) => setError(e.message),
    )
  }

  if (!settings) return error ? <p role="alert" className="error">{error}</p> : <p role="status">Loading…</p>

  return (
    <>
      <h2>Settings</h2>
      {message && <p role="status" className="note">{message}</p>}
      {error && <p role="alert" className="error">{error}</p>}

      <fieldset>
        <legend>Show temperatures in</legend>
        {(['C', 'F'] as const).map((unit) => (
          <label key={unit} className="choice">
            <input type="radio" name="display-unit" checked={settings.display_unit === unit} onChange={() => save({ display_unit: unit })} />°{unit}
          </label>
        ))}
      </fieldset>
      <LimitForm key={`${settings.limit}-${settings.display_unit}`} limit={settings.limit} unit={settings.display_unit}
        onSave={(limit) => save({ limit })} />
      <IntervalForm minutes={settings.default_interval_minutes} onSave={(m) => save({ default_interval_minutes: m })} />

      <h3>Loggers</h3>
      {loggers.length === 0 && <p>No loggers yet.</p>}
      <ul className="cards">
        {loggers.map((l) => (
          <li key={l.number}>
            <Link className="card" to={`/loggers/${encodeURIComponent(l.number)}`}>
              <strong>{l.number}</strong>
              <small>Files in °{l.unit}, every {l.interval_minutes} minutes</small>
            </Link>
          </li>
        ))}
      </ul>
      <p><Link to="/history">Past uploads</Link></p>
    </>
  )
}
