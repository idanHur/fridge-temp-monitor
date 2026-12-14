import { useState, type FormEvent } from 'react'
import type { ImportChoices, LoggerPreview, Preview, Unit } from '../api/types'
import { when } from '../format'

export interface KnownFridge {
  branch: string
  fridge: string
  logger: string | null
}

interface Props {
  preview: Preview
  fridges: KnownFridge[]
  loggers: string[]
  busy?: boolean
  onLookup: (logger: string) => Promise<LoggerPreview | undefined>
  onImport: (choices: ImportChoices) => void
}

const same = (a: string, b: string) =>
  a.replace(/\s/g, '').toLowerCase() === b.replace(/\s/g, '').toLowerCase()

interface LoggerSettings {
  unit: Unit
  interval: number
}

function SettingsFields({ id, found, value, onChange }: {
  id: string
  found: LoggerPreview
  value: LoggerSettings
  onChange: (value: LoggerSettings) => void
}) {
  return (
    <>
      {found.suggested_unit === 'F' && (
        <p className="note">
          {found.known && found.unit === 'C'
            ? 'These look like Fahrenheit, but this logger is saved as °C. Please check.'
            : 'These numbers look like Fahrenheit.'}
        </p>
      )}
      <fieldset>
        <legend>The file is in</legend>
        {(['C', 'F'] as const).map((unit) => (
          <label key={unit} className="choice">
            <input type="radio" name={`unit-${id}`} checked={value.unit === unit} onChange={() => onChange({ ...value, unit })} />
            °{unit}
          </label>
        ))}
      </fieldset>
      <label htmlFor={`interval-${id}`}>Minutes between readings</label>
      <input
        id={`interval-${id}`} type="number" inputMode="numeric" min={1} max={1440} required
        value={value.interval || ''}
        onChange={(e) => onChange({ ...value, interval: Number(e.target.value) })}
      />
    </>
  )
}

export default function PreviewForm({ preview, fridges, loggers, busy, onLookup, onImport }: Props) {
  const first = preview.loggers[0]
  const isSheet = preview.kind === 'sheet'
  const [logger, setLogger] = useState(first.number ?? '')
  const [found, setFound] = useState(first)
  const [branch, setBranch] = useState(first.current?.branch ?? '')
  const [fridge, setFridge] = useState(first.current?.fridge ?? '')
  const [movedAt, setMovedAt] = useState(first.first.slice(0, 16))
  const [settings, setSettings] = useState<LoggerSettings[]>(
    preview.loggers.map((l) => ({ unit: l.unit, interval: l.interval_minutes })),
  )

  const number = logger.replace(/\s/g, '').toUpperCase()
  const moved =
    !isSheet && found.current !== null && branch !== '' && fridge !== '' &&
    !(same(branch, found.current.branch) && same(fridge, found.current.fridge))
  const replaced = fridges.find((f) => same(f.branch, branch) && same(f.fridge, fridge))?.logger

  async function lookup() {
    const next = number && number !== found.number ? await onLookup(number) : undefined
    if (!next) return
    setFound(next)
    setSettings([{ unit: next.unit, interval: next.interval_minutes }])
    if (next.current) {
      setBranch(next.current.branch)
      setFridge(next.current.fridge)
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    const numbers = isSheet ? preview.loggers.map((l) => l.number!) : [number]
    onImport({
      ...(!isSheet && { logger: number, branch, fridge }),
      ...(moved && { moved_at: movedAt }),
      units: Object.fromEntries(numbers.map((n, i) => [n, settings[i].unit])),
      intervals: Object.fromEntries(numbers.map((n, i) => [n, settings[i].interval])),
    })
  }

  const change = (index: number) => (value: LoggerSettings) =>
    setSettings(settings.map((old, i) => (i === index ? value : old)))

  return (
    <form onSubmit={submit}>
      {isSheet ? (
        preview.loggers.map((l, i) => (
          <fieldset key={l.number} className="logger">
            <legend>{l.number} ({l.rows} rows)</legend>
            <ul>
              {l.fridges.map((f) => (
                <li key={`${f.branch}|${f.fridge}`}>
                  {f.branch}, {f.fridge} {f.is_new && <span className="badge warning">New fridge</span>}
                </li>
              ))}
            </ul>
            <SettingsFields id={l.number!} found={l} value={settings[i]} onChange={change(i)} />
          </fieldset>
        ))
      ) : (
        <>
          <p>{found.rows} readings, {when(found.first)} to {when(found.last)}</p>
          <label htmlFor="logger">Logger number</label>
          <input id="logger" list="known-loggers" required autoCapitalize="characters" autoCorrect="off"
            value={logger} onChange={(e) => setLogger(e.target.value)} onBlur={lookup} />
          <label htmlFor="branch">Branch</label>
          <input id="branch" list="known-branches" required value={branch} onChange={(e) => setBranch(e.target.value)} />
          <label htmlFor="fridge">Fridge</label>
          <input id="fridge" list="known-fridges" required value={fridge} onChange={(e) => setFridge(e.target.value)} />

          <datalist id="known-loggers">{loggers.map((n) => <option key={n} value={n} />)}</datalist>
          <datalist id="known-branches">
            {[...new Set(fridges.map((f) => f.branch))].map((b) => <option key={b} value={b} />)}
          </datalist>
          <datalist id="known-fridges">
            {fridges.filter((f) => same(f.branch, branch)).map((f) => <option key={f.fridge} value={f.fridge} />)}
          </datalist>

          {moved && (
            <>
              <p className="note">
                {number} is saved in {found.current!.branch}, {found.current!.fridge}. It will be moved.
              </p>
              <label htmlFor="moved">Moved on</label>
              <input id="moved" type="datetime-local" required value={movedAt} onChange={(e) => setMovedAt(e.target.value)} />
            </>
          )}
          {replaced && number && replaced !== number && (
            <p className="note">{number} will replace {replaced} in this fridge.</p>
          )}
          <SettingsFields id="file" found={found} value={settings[0]} onChange={change(0)} />
        </>
      )}

      {preview.rejected_count > 0 && (
        <details>
          <summary>Rows that will be skipped: {preview.rejected_count}</summary>
          <ul>{preview.rejected.map((r) => <li key={r.line}>Line {r.line}: {r.reason}</li>)}</ul>
        </details>
      )}
      <button type="submit" disabled={busy}>{busy ? 'Importing…' : 'Import'}</button>
    </form>
  )
}
