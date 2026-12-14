import { useEffect, useState } from 'react'
import { deleteUpload, getUploads } from '../api/client'
import type { UploadRecord } from '../api/types'
import UploadList from '../components/UploadList'

export default function HistoryPage() {
  const [uploads, setUploads] = useState<UploadRecord[]>()
  const [error, setError] = useState('')

  useEffect(() => {
    getUploads().then(setUploads, (e: Error) => setError(e.message))
  }, [])

  async function remove(id: number) {
    try {
      await deleteUpload(id)
      setUploads(await getUploads())
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <>
      <h2>Past uploads</h2>
      {error && <p role="alert" className="error">{error}</p>}
      {uploads ? <UploadList imports={uploads} onDelete={remove} /> : !error && <p role="status">Loading…</p>}
    </>
  )
}
