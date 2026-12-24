import { useEffect, useState } from 'react'

type Data = {
  purchases: number
  returns: number
  rows: { name: string; rate: number; excess: number; code: string }[]
}

const money = (n: number) => 'GBP ' + Math.round(n).toLocaleString()

export default function Impact() {
  const [data, setData] = useState<Data | null>(null)
  const [cost, setCost] = useState(5)
  const [cut, setCut] = useState(10)

  useEffect(() => {
    fetch('/api/v1/analytics/financial-impact').then(r => r.json()).then(setData)
  }, [])

  if (!data) return <p className="p-6">Loading...</p>

  return (
    <div className="p-6">
      <h1 className="mb-4 text-2xl font-bold">Business Impact</h1>
      <label className="mr-4">Cost per return (GBP)
        <input type="number" min="0" className="ml-2 w-24 rounded border p-1"
          value={cost} onChange={e => setCost(+e.target.value)} />
      </label>
      <label>Reduce returns by {cut}%
        <input type="range" min="0" max="50" className="ml-2 align-middle"
          value={cut} onChange={e => setCut(+e.target.value)} />
      </label>
      <p className="mt-4">Returns: {data.returns.toLocaleString()} of {data.purchases.toLocaleString()} purchases</p>
      <p>Estimated return cost: {money(data.returns * cost)}</p>
      <p className="text-xl font-bold">Scenario saving: {money(data.returns * cost * cut / 100)}</p>

      <h2 className="mt-6 mb-2 text-lg font-bold">Recommendations</h2>
      {data.rows.length === 0 && <p>No product type is clearly above average.</p>}
      {data.rows.map(r => (
        <div key={r.name} className="mb-2 rounded border p-3">
          <p className="font-bold">{r.name}: {(r.rate * 100).toFixed(1)}% returned</p>
          <p>{r.excess.toLocaleString()} excess returns, about {money(r.excess * cost)}</p>
          <p>Action: review listings, size information and quality. Check what reason code {r.code} means.</p>
        </div>
      ))}
      <p className="mt-4 text-sm">Scenario estimates from a historical sample and your assumed cost. Not guaranteed savings.</p>
    </div>
  )
}