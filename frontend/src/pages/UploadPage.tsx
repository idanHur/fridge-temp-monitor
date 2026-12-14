import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { getLoggers, getOverview, importFile, previewFile } from '../api/client'
import type { ImportChoices, ImportResult, Preview, Unit } from '../api/types'
import Icon from '../components/Icon'
import PreviewForm, { type KnownFridge } from '../components/PreviewForm'
import { issueText, when } from '../format'

interface Known {
  fridges: KnownFridge[]
  loggers: string[]
  unit: Unit
}

function FileCard({ file, known, onImported }: { file: File; known: Known; onImported: () => void }) {
  const [preview, setPreview] = useState<Preview>()
  const [result, setResult] = useState<ImportResult>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    previewFile(file).then(setPreview, (e: Error) => setError(e.message))
  }, [file])

  async function save(choices: ImportChoices) {
    setBusy(true)
    setError('')
    try {
      setResult(await importFile(file, choices))
      onImported()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  let body
  if (result) {
    const rows = result.import.items.reduce((sum, item) => sum + item.rows, 0)
    body = (
      <div role="status">
        <p><strong>Imported {rows} readings.</strong></p>
        <ul>
          {result.issues.map((issue, i) => (
            <li key={i}>
              {issue.fridge && `${issue.branch}, ${issue.fridge}: `}
              {issueText(issue, known.unit)}
            </li>
          ))}
        </ul>
        <Link to="/">See all fridges</Link>
      </div>
    )
  } else if (preview?.already_uploaded) {
    body = <p>Already uploaded on {when(preview.already_uploaded)}. Nothing to do.</p>
  } else if (preview) {
    body = (
      <PreviewForm
        preview={preview} fridges={known.fridges} loggers={known.loggers} busy={busy}
        onLookup={async (logger) => (await previewFile(file, logger)).loggers[0]}
        onImport={save}
      />
    )
  } else if (!error) {
    body = <p role="status">Reading the file…</p>
  }

  return (
    <article className="file">
      <h2>{file.name}</h2>
      {error && <p role="alert" className="error">{error}</p>}
      {body}
    </article>
  )
}

export default function UploadPage() {
  const [files, setFiles] = useState<{ id: number; file: File }[]>([])
  const [known, setKnown] = useState<Known>({ fridges: [], loggers: [], unit: 'C' })
  const [imported, setImported] = useState(0)

  useEffect(() => {
    Promise.all([getOverview(), getLoggers()]).then(([overview, loggers]) =>
      setKnown({
        fridges: overview.fridges,
        loggers: loggers.map((l) => l.number),
        unit: overview.settings.display_unit,
      }),
    )
  }, [imported])

  return (
    <>
      <h2>Upload</h2>
      <div className="dropzone">
        <Icon name="upload" />
        <label htmlFor="files">Choose files or drop them here</label>
        <span className="muted">Logger files or the combined sheet, CSV or Excel</span>
        <input
        id="files" type="file" multiple accept=".csv,.txt,.xlsx,.xlsm,text/csv"
        onChange={(e) => {
          const picked = Array.from(e.target.files ?? [], (file, i) => ({ id: Date.now() + i, file }))
          setFiles((old) => [...old, ...picked])
          e.target.value = ''
        }}
        />
      </div>
      <p><Link to="/history">Past uploads (delete a wrong one)</Link></p>
      {files.map(({ id, file }) => (
        <FileCard key={id} file={file} known={known} onImported={() => setImported((n) => n + 1)} />
      ))}
    </>
  )
}
