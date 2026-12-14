import { useState } from 'react'
import type { UploadRecord } from '../api/types'
import { when } from '../format'
import ConfirmDialog from './ConfirmDialog'

export default function UploadList({ imports, onDelete }: {
  imports: UploadRecord[]
  onDelete: (id: number) => void
}) {
  const [pending, setPending] = useState<UploadRecord>()
  if (!imports.length) return <p>Nothing has been uploaded yet.</p>

  return (
    <>
      <ul className="cards">
        {imports.map((upload) => (
          <li key={upload.id} className="card incident">
            <strong>{upload.filename}</strong>
            <small>Uploaded {when(upload.uploaded_at)}</small>
            {upload.items.map((item, i) => (
              <span key={i}>
                {item.logger}: {item.branch ?? '?'}, {item.fridge ?? '?'}. {item.rows} rows, {when(item.first_time)} to {when(item.last_time)}
              </span>
            ))}
            <button type="button" className="secondary" aria-label={`Delete upload ${upload.filename}`} onClick={() => setPending(upload)}>
              Delete
            </button>
          </li>
        ))}
      </ul>
      {pending && (
        <ConfirmDialog
          title="Delete this upload?" confirmLabel="Delete upload" onCancel={() => setPending(undefined)}
          onConfirm={() => { onDelete(pending.id); setPending(undefined) }}
        >
          <p>
            The readings and logger moves that came from {pending.filename} are removed. To put them somewhere else,
            upload the file again.
          </p>
        </ConfirmDialog>
      )}
    </>
  )
}
