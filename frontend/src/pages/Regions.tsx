import { useEffect, useState } from 'react'
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export default function Regions() {
  const [data, setData] = useState<{ country: string; sales: number; rate: number }[]>([])

  useEffect(() => {
    fetch('/api/v1/analytics/regions').then(r => r.json()).then(setData)
  }, [])

  return (
    <div className="p-6">
      <h1 className="mb-4 text-2xl font-bold">Return rate by shipping country</h1>
      <ResponsiveContainer width="100%" height={350}>
        <BarChart data={data}>
          <XAxis dataKey="country" interval={0} /><YAxis unit="%" /><Tooltip />
          <Bar dataKey="rate" fill="#6366f1" />
        </BarChart>
      </ResponsiveContainer>
      <p className="mt-3 text-sm">Countries are anonymised. Differences may reflect the mix of customers and products.</p>
    </div>
  )
}
