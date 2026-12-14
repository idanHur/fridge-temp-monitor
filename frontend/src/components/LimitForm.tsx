import { useState, type FormEvent } from 'react'
import type { Unit } from '../api/types'
import { temperature } from '../format'
import ConfirmDialog from './ConfirmDialog'

const shown = (celsius: number, unit: Unit) =>
  Math.round((unit === 'F' ? (celsius * 9) / 5 + 32 : celsius) * 10) / 10

export default function LimitForm({ limit, unit, onSave }: {
  limit: number // °C
  unit: Unit
  onSave: (celsius: number) => void
}) {
  const [value, setValue] = useState(String(shown(limit, unit)))
  const [pending, setPending] = useState<number>()

  function submit(event: FormEvent) {
    event.preventDefault()
    if (Number(value) === shown(limit, unit)) return
    const celsius = unit === 'F' ? ((Number(value) - 32) * 5) / 9 : Number(value)
    setPending(Math.round(celsius * 10000) / 10000)
  }

  return (
    <form onSubmit={submit}>
      <label htmlFor="limit">Temperature limit (°{unit})</label>
      <input id="limit" type="number" step="0.1" required value={value} onChange={(e) => setValue(e.target.value)} />
      <button type="submit">Save limit</button>
      {pending !== undefined && (
        <ConfirmDialog
          title="Change the limit?" confirmLabel="Change limit" onCancel={() => setPending(undefined)}
          onConfirm={() => { onSave(pending); setPending(undefined) }}
        >
          <p>
            The limit changes from {temperature(limit, unit)} to {temperature(pending, unit)} for all fridges.
            Past incidents are recalculated.
          </p>
        </ConfirmDialog>
      )}
    </form>
  )
}
