"""Run once from the ReturnIQ folder:  python complete_returniq.py
Adds batch upload, monitoring, unusual-variant detection and tests."""
from pathlib import Path

EXTRAS = r'''
import io, os, re
import numpy as np
import pandas as pd
from fastapi import APIRouter, Body, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import engine, Prediction

ART = Path(__file__).resolve().parents[2] / 'ml' / 'artifacts'
BASELINE = 0.553  # return rate in the training data
MAX_ROWS = 500


def build_router(predict, Purchase):
    router = APIRouter(prefix='/api/v1')

    @router.post('/predict/batch')
    def batch(data: bytes = Body(..., media_type='text/csv'),
              x_admin_key: str = Header('')):
        key = os.environ.get('ADMIN_KEY')
        if key and x_admin_key != key:
            raise HTTPException(401, 'Wrong or missing admin key')
        try:
            df = pd.read_csv(io.BytesIO(data), dtype=str)
        except Exception:
            raise HTTPException(400, 'This file is not a readable CSV')
        if not set(df.columns) & set(Purchase.model_fields):
            raise HTTPException(400, 'No recognised column names')
        if len(df) > MAX_ROWS:
            raise HTTPException(400, f'Upload at most {MAX_ROWS} rows')
        results = []
        for i, row in enumerate(df.to_dict('records'), start=1):
            values = {k: v for k, v in row.items() if pd.notna(v)}
            try:
                for name in ['customer_id', 'variant_id']:
                    if name in values and not re.fullmatch(r'-?\d+', values[name]):
                        raise ValueError(name)
                out = predict(Purchase(**values))
                results.append({'row': i, 'probability': out['probability'],
                                'risk': out['risk']})
            except ValueError:
                results.append({'row': i, 'probability': None, 'risk': 'invalid row'})
        return results

    @router.get('/monitoring')
    def monitoring():
        with Session(engine) as db:
            rows = db.scalars(select(Prediction)).all()
        days = {}
        for r in rows:
            days.setdefault(str(r.created_at)[:10], []).append(r.probability)
        average = sum(r.probability for r in rows) / len(rows) if rows else 0
        return {'total': len(rows), 'average': average, 'baseline': BASELINE,
                'drift': len(rows) >= 30 and abs(average - BASELINE) > 0.1,
                'daily': [{'day': d, 'average': round(sum(v) / len(v) * 100, 1)}
                          for d, v in sorted(days.items())]}

    @router.get('/analytics/anomalies')
    def anomalies():
        df = pd.read_parquet(ART / 'fit.parquet',
                             columns=['hash(variantID)', 'productType', 'isReturned'])
        usual = df.groupby('productType')['isReturned'].mean()
        g = df.groupby(['hash(variantID)', 'productType'])['isReturned'].agg(['count', 'mean'])
        g = g[g['count'] >= 30].reset_index()
        p = g['productType'].map(usual)
        g['usual'] = p
        g['z'] = (g['mean'] - p) / np.sqrt(p * (1 - p) / g['count'])
        top = g[g['z'] > 4].sort_values('z', ascending=False).head(15)
        return [{'variant': str(r['hash(variantID)']), 'type': r['productType'],
                 'sales': int(r['count']), 'rate': float(r['mean']),
                 'usual': float(r['usual'])} for r in top.to_dict('records')]

    return router
'''.replace("import io, os, re\n", "import io, os, re\nfrom pathlib import Path\n")

PAGE = r'''import { useEffect, useState } from 'react'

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
'''

API_TEST = r'''
import os
os.environ['DATABASE_URL'] = 'sqlite:///test.db'
os.environ['ADMIN_KEY'] = ''

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
CSV = {'Content-Type': 'text/csv'}

def test_batch():
    r = client.post('/api/v1/predict/batch', headers=CSV, content='age,price\n28,30\nabc,30\n')
    assert r.status_code == 200
    assert r.json()[0]['probability'] is not None
    assert r.json()[1]['risk'] == 'invalid row'

def test_batch_needs_key_when_set(monkeypatch):
    monkeypatch.setenv('ADMIN_KEY', 'secret')
    r = client.post('/api/v1/predict/batch', headers=CSV, content='age\n28\n')
    assert r.status_code == 401

def test_operations_data():
    assert client.get('/api/v1/monitoring').status_code == 200
    assert client.get('/api/v1/analytics/anomalies').status_code == 200
'''

UI_TEST = r'''import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import Operations from './Operations'

test('shows the batch upload section', () => {
  vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
  render(<Operations />)
  expect(screen.getByText('Batch prediction')).toBeTruthy()
})
'''


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    print('wrote', path)


main = Path('backend/app/main.py')
app = Path('frontend/src/App.tsx')
if not main.exists() or not app.exists():
    raise SystemExit('Run this from the ReturnIQ folder.')

write('backend/app/extras.py', EXTRAS)
write('frontend/src/pages/Operations.tsx', PAGE)
write('frontend/src/pages/Operations.test.tsx', UI_TEST)
write('backend/tests/test_extras.py', API_TEST)

code = main.read_text(encoding='utf-8-sig')
if 'build_router' not in code:
    code += ('\n\nfrom app.extras import build_router\n'
             'app.include_router(build_router(predict, Purchase))\n')
    write(main, code)

code = app.read_text(encoding='utf-8-sig')
if 'Operations' not in code:
    code = code.replace("const PAGES = {",
                        "import Operations from './pages/Operations'\n\nconst PAGES = {", 1)
    code = code.replace("  'Business Impact': Impact,",
                        "  'Business Impact': Impact,\n  Operations,")
    write(app, code)

print('Done.' if '  Operations,' in app.read_text(encoding='utf-8')
      else 'Add "Operations," to PAGES in App.tsx by hand.')