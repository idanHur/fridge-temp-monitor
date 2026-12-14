import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { getLoggerInfos } from '../api/client'

/** On the fridge page: manage its logger, or choose one for an empty fridge. */
export default function LoggerSection({ fridge }: {
  fridge: { branch: string; fridge: string; logger: string | null }
}) {
  const [numbers, setNumbers] = useState<string[]>([])
  const navigate = useNavigate()

  useEffect(() => {
    if (!fridge.logger) getLoggerInfos().then((all) => setNumbers(all.map((l) => l.number)), () => {})
  }, [fridge.logger])

  if (fridge.logger) {
    return <p><Link to={`/loggers/${encodeURIComponent(fridge.logger)}`}>Move logger {fridge.logger} or see its history</Link></p>
  }
  const target = new URLSearchParams({ branch: fridge.branch, fridge: fridge.fridge })
  return (
    <>
      <label htmlFor="assign">Put a logger in this fridge</label>
      <select id="assign" value="" onChange={(e) => navigate(`/loggers/${encodeURIComponent(e.target.value)}?${target}`)}>
        <option value="" disabled>Choose a logger…</option>
        {numbers.map((n) => <option key={n}>{n}</option>)}
      </select>
    </>
  )
}
