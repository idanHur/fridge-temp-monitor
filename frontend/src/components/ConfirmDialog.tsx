import { useEffect, useId, useRef, type ReactNode } from 'react'

/** Shown only while a confirmation is pending. Cancel has the focus, being the safe choice. */
export default function ConfirmDialog({ title, confirmLabel, onConfirm, onCancel, children }: {
  title: string
  confirmLabel: string
  onConfirm: () => void
  onCancel: () => void
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()

  useEffect(() => {
    if (ref.current && !ref.current.open) ref.current.showModal()
  }, [])

  return (
    <dialog ref={ref} aria-labelledby={titleId} onCancel={onCancel}>
      <h1 id={titleId}>{title}</h1>
      {children}
      <div className="buttons">
        <button type="button" className="secondary" autoFocus onClick={onCancel}>Cancel</button>
        <button type="button" onClick={onConfirm}>{confirmLabel}</button>
      </div>
    </dialog>
  )
}
