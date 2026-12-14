import { useState } from 'react'
import type { Move, MoveChange } from '../api/types'
import { when } from '../format'
import ConfirmDialog from './ConfirmDialog'
import MoveForm from './MoveForm'
import type { KnownFridge } from './PreviewForm'

const place = (move: Move) => (move.fridge ? `${move.branch}, ${move.fridge}` : 'no fridge')
const since = (move: Move) => (move.start ? `From ${when(move.start)}` : 'From the beginning')

type Pending = { move: Move; change?: MoveChange }

export default function MoveHistory({ moves, fridges, onDelete, onEdit }: {
  moves: Move[]
  fridges: KnownFridge[]
  onDelete: (id: number) => void
  onEdit: (id: number, change: MoveChange) => void
}) {
  const [pending, setPending] = useState<Pending>()
  const [editing, setEditing] = useState<number>()

  const before = pending && moves[moves.indexOf(pending.move) - 1]
  const count = pending?.move.readings ?? 0
  // The fridge the readings return to may meanwhile hold another logger.
  const occupant = before?.fridge
    ? fridges.find((f) => f.branch === before.branch && f.fridge === before.fridge)?.logger
    : undefined

  function confirm() {
    if (pending!.change) onEdit(pending!.move.id, pending!.change)
    else onDelete(pending!.move.id)
    setPending(undefined)
    setEditing(undefined)
  }

  function review(move: Move, edited: Required<MoveChange>) {
    const change: MoveChange = {}
    if (edited.branch !== (move.branch ?? '') || edited.fridge !== (move.fridge ?? '')) {
      change.branch = edited.branch
      change.fridge = edited.fridge
    }
    if (edited.start && edited.start !== (move.start?.slice(0, 16) ?? '')) change.start = edited.start
    if (Object.keys(change).length) setPending({ move, change })
    else setEditing(undefined)
  }

  return (
    <>
      <ul className="cards">
        {moves.map((move) => (
          <li key={move.id} className="card incident">
            <strong>{move.fridge ? place(move) : 'Taken out of its fridge'}</strong>
            <span>{since(move)}, {move.readings} readings</span>
            <small>{move.by_upload ? 'Recorded by an upload' : 'Entered by hand'}</small>
            <div className="buttons">
              <button type="button" className="secondary" onClick={() => setEditing(editing === move.id ? undefined : move.id)}>
                {editing === move.id ? 'Close' : 'Edit'}
              </button>
              <button type="button" className="secondary" aria-label={`Delete move to ${place(move)}`} onClick={() => setPending({ move })}>
                Delete
              </button>
            </div>
            {editing === move.id && (
              <MoveForm
                fridges={fridges} submitLabel="Save change" dateRequired={move.start !== null}
                initial={{ branch: move.branch ?? '', fridge: move.fridge ?? '', start: move.start?.slice(0, 16) ?? '' }}
                onSubmit={(edited) => review(move, edited)}
              />
            )}
          </li>
        ))}
      </ul>

      {pending && !pending.change && (
        <ConfirmDialog title="This move was a mistake?" confirmLabel="Delete move" onConfirm={confirm} onCancel={() => setPending(undefined)}>
          {before?.fridge ? (
            <p>
              This means the logger stayed in {place(before)}. {count} readings will show under {place(before)} instead of {place(pending.move)}.
            </p>
          ) : (
            <p>There is no earlier fridge, so {count} readings will not be in any fridge until you assign one.</p>
          )}
          {pending.move.replaced.length > 0 && (
            <p>{pending.move.replaced.join(' and ')} goes back into {place(pending.move)}, as before this move.</p>
          )}
          {occupant && <p className="note">{place(before!)} now has {occupant}. Check that only one logger should be there.</p>}
          <p>If the logger really moved and came back, cancel and use “Move logger” instead.</p>
        </ConfirmDialog>
      )}

      {pending?.change && (
        <ConfirmDialog title="Change this move?" confirmLabel="Change move" onConfirm={confirm} onCancel={() => setPending(undefined)}>
          {pending.change.fridge && (
            <p>{count} readings will show under {pending.change.branch}, {pending.change.fridge} instead of {place(pending.move)}.</p>
          )}
          {pending.change.start && (
            <p>The move will start on {when(pending.change.start)}, so readings around that time change fridge.</p>
          )}
        </ConfirmDialog>
      )}
    </>
  )
}
