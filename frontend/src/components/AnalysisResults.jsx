import { useState } from 'react'
import ServiceCard from './ServiceCard'
import CostComparisonChart from './CostComparisonChart'
import MissingServicesPanel from './MissingServicesPanel'
import ProviderSelector, { ALL_PROVIDERS } from './ProviderSelector'
import ConsolidatedTable from './ConsolidatedTable'

const TABS = [
  { id: 'services',     label: 'Detected Services' },
  { id: 'costs',        label: 'Cost Comparison' },
  { id: 'missing',      label: 'Missing Services' },
  { id: 'recs',         label: 'Recommendations' },
  { id: 'consolidated', label: 'All Services' },
]

function SummaryBanner({ result }) {
  const { cost_summary: cs } = result
  const cheapest = cs.cheapest_provider
  const providerLabels = { aws: 'AWS', azure: 'Azure', gcp: 'GCP', digitalocean: 'DigitalOcean', oracle: 'Oracle', ibm: 'IBM', linode: 'Linode' }
  const cheapestMin = cs[cheapest]?.min ?? 0

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
      {[
        { label: 'Services detected',     value: result.total_services,                              color: 'text-sky-700',    bg: 'bg-sky-50 border-sky-200' },
        { label: 'Missing / recommended', value: result.missing_services.length,                     color: 'text-orange-700', bg: 'bg-orange-50 border-orange-200' },
        { label: 'Best value provider',   value: providerLabels[cheapest] ?? cheapest,               color: 'text-green-700',  bg: 'bg-green-50 border-green-200' },
        { label: 'Best value min cost',   value: `from $${cheapestMin.toFixed(0)}/mo`,               color: 'text-emerald-700',bg: 'bg-emerald-50 border-emerald-200' },
      ].map(({ label, value, color, bg }) => (
        <div key={label} className={`rounded-xl border ${bg} px-4 py-3`}>
          <p className="text-xs text-slate-500">{label}</p>
          <p className={`text-xl font-bold mt-0.5 ${color}`}>{value}</p>
        </div>
      ))}
    </div>
  )
}

export default function AnalysisResults({ result, onReset }) {
  const [activeTab, setActiveTab] = useState('services')
  const [selectedProviders, setSelectedProviders] = useState(ALL_PROVIDERS.map(p => p.key))

  function exportCSV() {
    const providerKeys = ALL_PROVIDERS.map(p => p.key)
    const headers = ['Service', 'Type', 'Image', 'Version', ...providerKeys.map(p => `${p}_min_usd`), ...providerKeys.map(p => `${p}_typical_usd`)]
    const rows = result.detected_services.map(svc => {
      const perProvider = providerKeys.map(pk => {
        const rec = svc.recommendations?.find(r => r.provider === pk)
        return rec?.cost_range?.min ?? ''
      })
      const typicalPerProvider = providerKeys.map(pk => {
        const rec = svc.recommendations?.find(r => r.provider === pk)
        return rec?.cost_range?.typical ?? ''
      })
      return [svc.name, svc.service_type, svc.image ?? '', svc.image_tag ?? '', ...perProvider, ...typicalPerProvider]
    })

    const csv = [headers, ...rows]
      .map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(','))
      .join('\n')

    const blob = new Blob([csv], { type: 'text/csv' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${result.filename.replace(/\.[^.]+$/, '')}_analysis.csv`
    a.click()
    URL.revokeObjectURL(a.href)
  }

  return (
    <div>
      {/* File info + reset */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <p className="text-xs text-slate-400">Analysed file</p>
          <p className="font-semibold text-slate-800">{result.filename}
            <span className="ml-2 text-xs text-slate-400 font-normal">v{result.compose_version}</span>
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={exportCSV}
            className="text-sm bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200 rounded-lg px-3 py-1.5 font-medium transition-colors"
          >
            ⬇ Export CSV
          </button>
          <button
            onClick={onReset}
            className="text-sm text-sky-600 font-medium hover:underline"
          >
            ← Upload another file
          </button>
        </div>
      </div>

      <SummaryBanner result={result} />

      <ProviderSelector selected={selectedProviders} onChange={setSelectedProviders} />

      {/* Tab bar */}
      <div className="flex gap-1 border-b border-slate-200 mb-6">
        {TABS.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-2.5 text-sm font-medium rounded-t-lg transition-colors
              ${activeTab === tab.id
                ? 'bg-white border border-b-white border-slate-200 text-sky-600 -mb-px'
                : 'text-slate-500 hover:text-slate-700'
              }`}
          >
            {tab.label}
            {tab.id === 'missing' && result.missing_services.length > 0 && (
              <span className="ml-1.5 text-xs bg-orange-100 text-orange-700 rounded-full px-1.5 py-0.5">
                {result.missing_services.length}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Tab content */}
      {activeTab === 'services' && (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {result.detected_services.map(s => (
            <ServiceCard key={s.docker_name} service={s} selectedProviders={selectedProviders} />
          ))}
        </div>
      )}

      {activeTab === 'costs' && (
        <CostComparisonChart
          costSummary={result.cost_summary}
          detectedServices={result.detected_services}
          selectedProviders={selectedProviders}
        />
      )}

      {activeTab === 'missing' && (
        <MissingServicesPanel missingServices={result.missing_services} selectedProviders={selectedProviders} />
      )}

      {activeTab === 'consolidated' && (
        <ConsolidatedTable result={result} selectedProviders={selectedProviders} />
      )}

      {activeTab === 'recs' && (
        <div className="space-y-3">
          {result.general_recommendations.length === 0 ? (
            <p className="text-slate-400 text-center py-10">No additional recommendations.</p>
          ) : (
            result.general_recommendations.map((rec, i) => (
              <div key={i} className="flex gap-3 bg-white rounded-xl border border-slate-200 shadow-sm p-4">
                <span className="text-sky-500 mt-0.5 flex-shrink-0">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 18v-5.25m0 0a6.01 6.01 0 001.5-.189m-1.5.189a6.01 6.01 0 01-1.5-.189m3.75 7.478a12.06 12.06 0 01-4.5 0m3.75 2.311a14.978 14.978 0 01-3 0M12 3v2.25m6.364.386l-1.591 1.591M21 12h-2.25m-.386 6.364l-1.591-1.591M12 18.75V21m-4.773-4.227l-1.591 1.591M5.25 12H3m4.227-4.773L5.636 5.636" />
                  </svg>
                </span>
                <p className="text-sm text-slate-700 leading-relaxed">{rec}</p>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  )
}
