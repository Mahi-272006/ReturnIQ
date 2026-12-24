import { useEffect, useState } from 'react'
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export default function Explainability() {
  const [data, setData] = useState<{ feature: string; impact: number }[]>([])

  useEffect(() => {
    fetch('/api/v1/explainability/global').then(r => r.json()).then(setData)
  }, [])

  return (
    <div className="p-6">
      <h1 className="mb-4 text-2xl font-bold">What drives predictions</h1>
      <ResponsiveContainer width="100%" height={450}>
        <BarChart data={data} layout="vertical">
          <XAxis type="number" />
          <YAxis type="category" dataKey="feature" width={220} interval={0} />
          <Tooltip />
          <Bar dataKey="impact" fill="#6366f1" />
        </BarChart>
      </ResponsiveContainer>
      <p className="mt-3 text-sm">Average absolute SHAP value on a validation sample. This shows model behaviour, not the cause of returns.</p>
    </div>
  )
}
