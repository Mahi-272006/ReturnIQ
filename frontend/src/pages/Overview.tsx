import { useEffect, useState } from 'react'
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

type Data = {
  total: number
  average: number
  risk: Record<string, number>
  recent: { id: number; probability: number; risk: string }[]
}

export default function Overview() {
  const [data, setData] = useState<Data | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/v1/dashboard/overview')
      .then(r => { if (!r.ok) throw new Error(`Request failed (${r.status})`); return r.json() })
      .then(setData)
      .catch(e => setError(String(e)))
  }, [])

  if (error) return <p className="p-6 text-red-600">{error}</p>
  if (!data) return <p className="p-6">Loading...</p>

  const cards = [['Predictions', data.total],
    ['Average risk', `${(data.average * 100).toFixed(1)}%`],
    ['High risk', data.risk.high]]

  return (
    <div className="p-6">
      <h1 className="mb-4 text-2xl font-bold">Overview</h1>
      <div className="mb-6 grid grid-cols-3 gap-4">
        {cards.map(([label, value]) => (
          <div key={label} className="rounded border p-4">
            <p className="text-sm">{label}</p>
            <p className="text-3xl font-bold">{value}</p>
          </div>
        ))}
      </div>
      <ResponsiveContainer width="100%" height={250}>
        <BarChart data={Object.entries(data.risk).map(([name, count]) => ({ name, count }))}>
          <XAxis dataKey="name" /><YAxis allowDecimals={false} /><Tooltip />
          <Bar dataKey="count" fill="#6366f1" />
        </BarChart>
      </ResponsiveContainer>
      <h2 className="mt-6 mb-2 font-bold">Recent predictions</h2>
      {data.recent.map(r => (
        <p key={r.id}>#{r.id}: {(r.probability * 100).toFixed(1)}% ({r.risk})</p>
      ))}
    </div>
  )
}