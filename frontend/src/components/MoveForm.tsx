import { useId, useState, type FormEvent } from 'react'
import type { MoveChange } from '../api/types'
import type { KnownFridge } from './PreviewForm'

export default function MoveForm({ fridges, initial, submitLabel, dateRequired = true, onSubmit }: {
  fridges: KnownFridge[]
  initial: Required<MoveChange>
  submitLabel: string
  dateRequired?: boolean
  onSubmit: (move: Required<MoveChange>) => void
}) {
  const [move, setMove] = useState(initial)
  const id = useId()
  const set = (name: keyof MoveChange) => (e: { target: { value: string } }) =>
    setMove({ ...move, [name]: e.target.value })

  function submit(event: FormEvent) {
    event.preventDefault()
    onSubmit(move)
  }

  return (
    <form onSubmit={submit}>
      <label htmlFor={`${id}-branch`}>Branch</label>
      <input id={`${id}-branch`} list={`${id}-branches`} required value={move.branch} onChange={set('branch')} />
      <label htmlFor={`${id}-fridge`}>Fridge</label>
      <input id={`${id}-fridge`} list={`${id}-fridges`} required value={move.fridge} onChange={set('fridge')} />
      <label htmlFor={`${id}-start`}>Moved on</label>
      <input id={`${id}-start`} type="datetime-local" required={dateRequired} value={move.start} onChange={set('start')} />
      <datalist id={`${id}-branches`}>
        {[...new Set(fridges.map((f) => f.branch))].map((b) => <option key={b} value={b} />)}
      </datalist>
      <datalist id={`${id}-fridges`}>
        {fridges.filter((f) => f.branch === move.branch).map((f) => <option key={f.fridge} value={f.fridge} />)}
      </datalist>
      <button type="submit">{submitLabel}</button>
    </form>
  )
}
