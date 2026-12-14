import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { useParams, useSearchParams } from 'react-router'
import { addMove, changeLogger, deleteMove, editMove, getLoggerInfos, getMoves, getOverview } from '../api/client'
import type { FridgeSummary, LoggerInfo, Move } from '../api/types'
import ConfirmDialog from '../components/ConfirmDialog'
import MoveForm from '../components/MoveForm'
import MoveHistory from '../components/MoveHistory'

function now() {
  const d = new Date()
  return new Date(d.getTime() - d.getTimezoneOffset() * 60_000).toISOString().slice(0, 16)
}

function LoggerSettings({ logger, onSave }: { logger: LoggerInfo; onSave: (change: Partial<LoggerInfo>) => void }) {
  const [unit, setUnit] = useState(logger.unit)
  const [interval, setInterval] = useState(logger.interval_minutes)
  const [asking, setAsking] = useState(false)

  function submit(event: FormEvent) {
    event.preventDefault()
    if (unit !== logger.unit || interval !== logger.interval_minutes) setAsking(true)
  }

  return (
    <form onSubmit={submit}>
      <fieldset>
        <legend>Its files are in</legend>
        {(['C', 'F'] as const).map((u) => (
          <label key={u} className="choice">
            <input type="radio" name="logger-unit" checked={unit === u} onChange={() => setUnit(u)} />°{u}
          </label>
        ))}
      </fieldset>
      <label htmlFor="logger-interval">Minutes between readings</label>
      <input id="logger-interval" type="number" min={1} max={1440} required value={interval || ''} onChange={(e) => setInterval(Number(e.target.value))} />
      <button type="submit">Save logger settings</button>
      {asking && (
        <ConfirmDialog title="Change this logger?" confirmLabel="Change" onCancel={() => setAsking(false)}
          onConfirm={() => { onSave({ unit, interval_minutes: interval }); setAsking(false) }}>
          <p>All its past readings, gaps and incidents are recalculated.</p>
        </ConfirmDialog>
      )}
    </form>
  )
}

export default function LoggerPage() {
  const { number = '' } = useParams()
  const [params] = useSearchParams()
  const [data, setData] = useState<{ moves: Move[]; fridges: FridgeSummary[]; logger: LoggerInfo }>()
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0)

  const load = useCallback(async () => {
    const [moves, overview, loggers] = await Promise.all([getMoves(number), getOverview(), getLoggerInfos()])
    setData({ moves, fridges: overview.fridges, logger: loggers.find((l) => l.number === number)! })
    setVersion((v) => v + 1)
  }, [number])

  useEffect(() => {
    load().catch((e: Error) => setError(e.message))
  }, [load])

  async function run(action: () => Promise<unknown>, done: string) {
    setError('')
    setMessage('')
    try {
      await action()
      await load()
      setMessage(done)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  if (!data) return error ? <p role="alert" className="error">{error}</p> : <p role="status">Loading…</p>
  const current = data.fridges.find((f) => f.logger === data.logger.number)

  return (
    <>
      <h2>Logger {number}</h2>
      <p>{current ? `Now in ${current.branch}, ${current.fridge}.` : 'Not in any fridge now.'}</p>
      {message && <p role="status" className="note">{message}</p>}
      {error && <p role="alert" className="error">{error}</p>}

      <h3>Move logger</h3>
      <MoveForm
        key={`move-${version}`} fridges={data.fridges} submitLabel="Move logger"
        initial={{ branch: params.get('branch') ?? '', fridge: params.get('fridge') ?? '', start: now() }}
        onSubmit={(move) =>
          run(async () => {
            if (current && move.branch === current.branch && move.fridge === current.fridge) {
              throw new Error('The logger is already in that fridge.')
            }
            await addMove(number, move)
          }, 'Logger moved.')
        }
      />

      <h3>Move history</h3>
      <MoveHistory
        moves={data.moves} fridges={data.fridges}
        onDelete={(id) => run(() => deleteMove(id), 'Move deleted.')}
        onEdit={(id, change) => run(() => editMove(id, change), 'Move changed.')}
      />

      <h3>Logger settings</h3>
      <LoggerSettings key={`settings-${version}`} logger={data.logger}
        onSave={(change) => run(() => changeLogger(number, change), 'Logger saved.')} />
    </>
  )
}
