import { useState } from 'react'
import Overview from './pages/Overview'
import RiskPrediction from './pages/RiskPrediction'
import ProductInsights from './pages/ProductInsights'
import ReturnReasons from './pages/ReturnReasons'
import Regions from './pages/Regions'
import Explainability from './pages/Explainability'
import Impact from './pages/Impact'

import Operations from './pages/Operations'

import Recommendations from './pages/Recommendations'

const PAGES = {
  Recommendations,
  Overview,
  'Risk Prediction': RiskPrediction,
  'Product Insights': ProductInsights,
  'Return Reasons': ReturnReasons,
  'Regional Analytics': Regions,
  Explainability,
  'Business Impact': Impact,
  Operations,
}

export default function App() {
  const [page, setPage] = useState<keyof typeof PAGES>('Overview')
  const Page = PAGES[page]

  return (
    <div className="flex min-h-screen">
      <nav className="w-56 shrink-0 bg-slate-900 p-4 text-slate-300">
        <p className="text-2xl font-bold text-white">ReturnIQ</p>
        <p className="mb-6 text-xs">Return risk intelligence</p>
        {(Object.keys(PAGES) as (keyof typeof PAGES)[]).map(name => (
          <button key={name} onClick={() => setPage(name)}
            className={`mb-1 block w-full rounded-lg px-3 py-2 text-left ${
              page === name ? 'bg-indigo-600 text-white' : 'hover:bg-slate-800'}`}>
            {name}
          </button>
        ))}
      </nav>
      <main className="min-w-0 flex-1"><div className="mx-auto max-w-5xl"><Page /></div></main>
    </div>
  )
}
