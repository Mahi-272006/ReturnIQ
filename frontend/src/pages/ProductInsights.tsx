import { useEffect, useState } from 'react'

type Data = {
  overall: number
  rows: { name: string; sales: number; rate: number; flag: boolean }[]
}

export default function ProductInsights() {
  const [by, setBy] = useState('productType')
  const [data, setData] = useState<Data | null>(null)

  useEffect(() => {
    fetch(`/api/v1/analytics/products?by=${by}`).then(r => r.json()).then(setData)
  }, [by])

  return (
    <div className="p-6">
      <h1 className="mb-4 text-2xl font-bold">Product Insights</h1>
      <select className="mb-4 rounded border p-2" value={by} onChange={e => setBy(e.target.value)}>
        <option value="productType">Product type</option>
        <option value="brandDesc">Brand</option>
        <option value="variant">Variant</option>
      </select>
      {data && <>
        <p className="mb-3">Average return rate: {(data.overall * 100).toFixed(1)}%</p>
        <table className="w-full text-left">
          <thead><tr><th>Name</th><th>Sales</th><th>Return rate</th><th>Status</th></tr></thead>
          <tbody>
            {data.rows.map(r => (
              <tr key={r.name} className="border-t">
                <td className="py-1">{r.name}</td><td>{r.sales}</td>
                <td>{(r.rate * 100).toFixed(1)}%</td>
                <td>{r.flag ? 'Needs investigation' : 'Normal'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </>}
    </div>
  )
}