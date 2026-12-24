import { useState } from 'react'
import Overview from './pages/Overview'
import RiskPrediction from './pages/RiskPrediction'
import ProductInsights from './pages/ProductInsights'
import ReturnReasons from './pages/ReturnReasons'

import Impact from './pages/Impact'

import Explainability from './pages/Explainability'

import Regions from './pages/Regions'

const PAGES = {
  'Regional Analytics': Regions,
  Explainability,
  'Business Impact': Impact,
  Overview,
  'Risk Prediction': RiskPrediction,
  'Product Insights': ProductInsights,
  'Return Reasons': ReturnReasons,
}

export default function App() {
  const [page, setPage] = useState<keyof typeof PAGES>('Overview')
  const Page = PAGES[page]

  return (
    <div className="flex min-h-screen">
      <nav className="w-52 shrink-0 bg-slate-900 p-4 text-white">
        <p className="mb-6 text-xl font-bold">ReturnIQ</p>
        {(Object.keys(PAGES) as (keyof typeof PAGES)[]).map(name => (
          <button key={name} onClick={() => setPage(name)}
            className={`mb-1 block w-full rounded p-2 text-left ${page === name ? 'bg-indigo-600' : ''}`}>
            {name}
          </button>
        ))}
      </nav>
      <div className="flex-1"><Page /></div>
    </div>
  )
}
