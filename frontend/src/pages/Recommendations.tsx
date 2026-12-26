import { useEffect, useState } from 'react'

type Item = { level: string; name: string; rate: number; usual: number; excess: number; action: string }

export default function Recommendations() {
  const [items, setItems] = useState<Item[]>([])
  const [level, setLevel] = useState('All')

  useEffect(() => {
    fetch('/api/v1/recommendations').then(r => r.json()).then(setItems)
  }, [])

  const shown = items.filter(i => level === 'All' || i.level === level)

  return (
    <div className="p-6">
      <h1 className="mb-4 text-2xl font-bold">Recommendations</h1>
      <select className="mb-4" value={level} onChange={e => setLevel(e.target.value)}>
        {['All', 'Product type', 'Brand', 'Variant'].map(l => <option key={l}>{l}</option>)}
      </select>
      {shown.map(i => (
        <div key={i.level + i.name} className="mb-3 rounded border p-4">
          <p className="font-bold">{i.level}: {i.name}</p>
          <p>{(i.rate * 100).toFixed(1)}% returned, usual {(i.usual * 100).toFixed(1)}%. {i.excess.toLocaleString()} excess returns.</p>
          <p>{i.action}.</p>
        </div>
      ))}
      <p className="text-sm">Rule-based suggestions to investigate. They do not show why items were returned.</p>
    </div>
  )
}
