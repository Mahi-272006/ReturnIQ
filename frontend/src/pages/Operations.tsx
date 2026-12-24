import { useEffect, useState } from 'react'

type Row = { row: number; probability: number | null; risk: string }
type Monitor = {
  total: number; average: number; baseline: number; drift: boolean
  daily: { day: string; average: number }[]
}
type Odd = { variant: string; type: string; sales: number; rate: number; usual: number }

const pct = (n: number) => `${(n * 100).toFixed(1)}%`
const SAMPLE = 'age,is_male,premier,shipping_country,product_type,brand,price,discount\n' +
  '28,0,0,Country_G,productType_B,Brand_K,30,15\n45,1,1,Country_C,productType_F,Brand_B,80,0\n'

export default function Operations() {
  const [key, setKey] = useState('')
  const [rows, setRows] = useState<Row[]>([])
  const [error, setError] = useState('')
  const [monitor, setMonitor] = useState<Monitor | null>(null)
  const [odd, setOdd] = useState<Odd[]>([])

  const loadMonitor = () =>
    fetch('/api/v1/monitoring').then(r => r.json()).then(setMonitor).catch(() => {})

  useEffect(() => {
    loadMonitor()
    fetch('/api/v1/analytics/anomalies').then(r => r.json()).then(setOdd).catch(() => {})
  }, [])

  async function upload(file: File) {
    setError('')
    setRows([])
    const res = await fetch('/api/v1/predict/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'text/csv', 'X-Admin-Key': key },
      body: await file.text(),
    })
    if (!res.ok) {
      const body = await res.json().catch(() => ({}))
      setError(body.detail ?? `Upload failed (${res.status})`)
      return
    }
    setRows(await res.json())
    loadMonitor()
  }

  const download = (name: string, text: string) => {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
    a.download = name
    a.click()
  }

  return (
    <div className="p-6">
      <h1 className="mb-4 text-2xl font-bold">Operations</h1>

      <h2 className="mb-2 text-lg font-bold">Batch prediction</h2>
      <p className="mb-2 text-sm">Upload a CSV with up to 500 purchases.</p>
      <div className="flex flex-wrap items-center gap-3">
        <input type="password" placeholder="Admin key" value={key} onChange={e => setKey(e.target.value)} />
        <input type="file" accept=".csv"
          onChange={e => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = '' }} />
        <button className="underline" onClick={() => download('sample.csv', SAMPLE)}>Download sample CSV</button>
      </div>
      {error && <p className="mt-2 text-red-600">{error}</p>}
      {rows.length > 0 && <>
        <button className="my-2 underline" onClick={() => download('results.csv',
          'row,probability,risk\n' + rows.map(r => `${r.row},${r.probability ?? ''},${r.risk}`).join('\n'))}>
          Download results
        </button>
        <table className="w-full text-left"><tbody>
          {rows.slice(0, 20).map(r => (
            <tr key={r.row} className="border-t"><td>Row {r.row}</td>
              <td>{r.probability === null ? '' : pct(r.probability)}</td><td>{r.risk}</td></tr>
          ))}
        </tbody></table>
      </>}

      <h2 className="mt-8 mb-2 text-lg font-bold">Model monitoring</h2>
      {monitor && <>
        <p>{monitor.total} predictions, average risk {pct(monitor.average)}, training return rate {pct(monitor.baseline)}</p>
        <p>{monitor.drift ? 'Average risk has moved more than 10 points from training. Check the inputs.'
          : monitor.total < 30 ? 'At least 30 predictions are needed to check for drift.' : 'No large drift in average risk.'}</p>
        {monitor.daily.map(d => <p key={d.day} className="text-sm">{d.day}: {d.average}%</p>)}
      </>}

      <h2 className="mt-8 mb-2 text-lg font-bold">Unusual variants</h2>
      <p className="mb-2 text-sm">Returned far more often than is usual for their product type.</p>
      <table className="w-full text-left">
        <thead><tr><th>Variant</th><th>Type</th><th>Sales</th><th>Return rate</th><th>Usual</th></tr></thead>
        <tbody>{odd.map(o => (
          <tr key={o.variant} className="border-t"><td>{o.variant}</td><td>{o.type}</td>
            <td>{o.sales}</td><td>{pct(o.rate)}</td><td>{pct(o.usual)}</td></tr>
        ))}</tbody>
      </table>
    </div>
  )
}
