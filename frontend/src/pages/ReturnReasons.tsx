import { useEffect, useState } from 'react'
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

type Data = Record<string, { code: string; share: number }[]>

export default function ReturnReasons() {
  const [data, setData] = useState<Data>({})
  const [type, setType] = useState('')

  useEffect(() => {
    fetch('/api/v1/returns/reasons').then(r => r.json()).then((d: Data) => {
      setData(d)
      setType(Object.keys(d)[0])
    })
  }, [])

  return (
    <div className="p-6">
      <h1 className="mb-4 text-2xl font-bold">Return Reasons</h1>
      <select className="mb-4 rounded border p-2" value={type} onChange={e => setType(e.target.value)}>
        {Object.keys(data).map(t => <option key={t}>{t}</option>)}
      </select>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data[type] ?? []}>
          <XAxis dataKey="code" /><YAxis unit="%" /><Tooltip />
          <Bar dataKey="share" fill="#6366f1" />
        </BarChart>
      </ResponsiveContainer>
      <p className="mt-3 text-sm">Reason codes are anonymised. These are historical summaries, not predictions.</p>
    </div>
  )
}