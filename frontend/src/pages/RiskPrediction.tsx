import { useState } from 'react'
import type { FormEvent } from 'react'

type Result = {
  probability: number
  risk: 'low' | 'medium' | 'high'
  factors: { factor: string; direction: string; strength: number }[]
}

const letters = (prefix: string, list: string) => [...list].map(l => `${prefix}_${l}`)
const SELECTS = {
  shipping_country: letters('Country', 'ABCDEFGHI'),
  product_type: [...letters('productType', 'ABCDEFGHIJ'), 'Jeans'],
  brand: letters('Brand', 'ABCDEFGIJK'),
}
const NUMBERS = ['age', 'price', 'discount'] as const
const COLORS = { low: 'bg-green-100', medium: 'bg-amber-100', high: 'bg-red-100' }

export default function App() {
  const [form, setForm] = useState<Record<string, string>>({
    customer_id: '', variant_id: '', age: '28', price: '30', discount: '15', is_male: '0', premier: '0',
    shipping_country: 'Country_G', product_type: 'productType_B', brand: 'Brand_K',
  })
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState('')

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setResult(null)
    try {
      const body = { ...form, customer_id: form.customer_id.trim() || null, variant_id: form.variant_id.trim() || null, age: +form.age, price: +form.price,
        discount: +form.discount, is_male: +form.is_male, premier: +form.premier }
      const res = await fetch('/api/v1/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      if (!res.ok) throw new Error(`Request failed (${res.status})`)
      setResult(await res.json())
    } catch (err) {
      setError(String(err))
    }
  }

  const field = (name: string, label: string, options?: [string, string][]) => (
    <label key={name} className="block text-sm">
      {label}
      {options ? (
        <select className="mt-1 w-full rounded border p-2" value={form[name]}
          onChange={e => setForm({ ...form, [name]: e.target.value })}>
          {options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
        </select>
      ) : (
        <input type="number" min="0" step="any" required className="mt-1 w-full rounded border p-2"
          value={form[name]} onChange={e => setForm({ ...form, [name]: e.target.value })} />
      )}
    </label>
  )

  return (
    <main className="mx-auto max-w-xl p-6">
      <h1 className="mb-4 text-2xl font-bold">ReturnIQ: Return Risk</h1>
      <form onSubmit={submit} className="grid grid-cols-2 gap-3">
        {(['customer_id', 'variant_id'] as const).map(n => (
          <label key={n} className="col-span-2 block text-sm">
            {n === 'customer_id' ? 'Customer ID (optional)' : 'Variant ID (optional)'}
            <input className="mt-1 w-full rounded border p-2" pattern="-?[0-9]+"
              value={form[n]} onChange={e => setForm({ ...form, [n]: e.target.value })} />
          </label>
        ))}
        <button type="button" className="col-span-2 rounded border p-2"
          onClick={() => fetch('/api/v1/examples').then(r => r.json()).then(x => setForm({ ...form, ...x }))}>
          Use example IDs
        </button>
        {NUMBERS.map(n => field(n, n === 'price' ? 'Price (GBP)' : n === 'age' ? 'Age' : 'Average discount'))}
        {field('is_male', 'Male', [['0', 'No'], ['1', 'Yes']])}
        {field('premier', 'Premier', [['0', 'No'], ['1', 'Yes']])}
        {Object.entries(SELECTS).map(([n, list]) =>
          field(n, n.replace('_', ' '), list.map(v => [v, v])))}
        <button className="col-span-2 rounded bg-black p-2 text-white">Predict</button>
      </form>

      {error && <p className="mt-4 text-red-600">{error}</p>}
      {result && (
        <section className={`mt-6 rounded p-4 text-black ${COLORS[result.risk]}`}>
          <p className="text-3xl font-bold">{(result.probability * 100).toFixed(1)}%</p>
          <p className="mb-3 capitalize">{result.risk} risk</p>
          {result.factors.map(f => (
            <p key={f.factor}>{f.factor}: {f.direction} ({f.strength})</p>
          ))}
        </section>
      )}
    </main>
  )
}

