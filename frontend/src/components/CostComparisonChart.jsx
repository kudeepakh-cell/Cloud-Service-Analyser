import { useState } from 'react'

const ALL_PROVIDERS = [
  { key: 'aws',          label: 'AWS',          color: '#FF9900' },
  { key: 'azure',        label: 'Azure',        color: '#0078D4' },
  { key: 'gcp',          label: 'GCP',          color: '#34A853' },
  { key: 'digitalocean', label: 'DigitalOcean', color: '#0080FF' },
  { key: 'oracle',       label: 'Oracle',       color: '#F80000' },
  { key: 'ibm',          label: 'IBM',          color: '#1261FE' },
  { key: 'linode',       label: 'Linode',       color: '#02B159' },
]

function SortButton({ label, active, dir, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`px-3 py-1 text-xs rounded-lg border font-medium transition-all ${
        active
          ? 'bg-slate-800 text-white border-slate-800'
          : 'bg-white text-slate-500 border-slate-200 hover:border-slate-400'
      }`}
    >
      {label} {active ? (dir === 'asc' ? '↑' : '↓') : ''}
    </button>
  )
}

function CostBar({ value, max }) {
  const pct = max > 0 ? Math.min(100, (value / max) * 100) : 0
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 bg-slate-100 rounded-full h-1.5 min-w-[40px]">
        <div className="h-1.5 rounded-full bg-slate-400" style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

export default function CostComparisonChart({ costSummary, detectedServices, selectedProviders }) {
  const [sortCol, setSortCol] = useState('min')
  const [sortDir, setSortDir] = useState('asc')

  const visibleProviders = selectedProviders
    ? ALL_PROVIDERS.filter(p => selectedProviders.includes(p.key))
    : ALL_PROVIDERS

  function handleSort(col) {
    if (sortCol === col) setSortDir(d => d === 'asc' ? 'desc' : 'asc')
    else { setSortCol(col); setSortDir('asc') }
  }

  // --- Table 1: Provider total cost summary, sortable ---
  const summaryRows = visibleProviders
    .map(p => ({ ...p, data: costSummary[p.key] ?? { min: 0, typical: 0, max: 0 } }))
    .sort((a, b) => {
      const diff = (a.data[sortCol] ?? 0) - (b.data[sortCol] ?? 0)
      return sortDir === 'asc' ? diff : -diff
    })

  const maxMin     = Math.max(...summaryRows.map(r => r.data.min ?? 0), 1)
  const maxTypical = Math.max(...summaryRows.map(r => r.data.typical ?? 0), 1)
  const maxMax     = Math.max(...summaryRows.map(r => r.data.max ?? 0), 1)
  const cheapestKey = [...summaryRows].sort((a, b) => (a.data.min ?? 0) - (b.data.min ?? 0))[0]?.key

  // --- Table 2: Per-service breakdown matrix (rows = services, cols = providers) ---
  // Each cell: managed service name + min cost
  return (
    <div className="space-y-8">

      {/* ── TABLE 1: Total Cost Summary ── */}
      <section>
        <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
          <h3 className="text-sm font-semibold text-slate-700">
            Total monthly cost estimate
            <span className="ml-2 text-xs font-normal text-slate-400">(detected + recommended services)</span>
          </h3>
          <div className="flex items-center gap-1.5">
            <span className="text-xs text-slate-400 mr-1">Sort by:</span>
            {['min', 'typical', 'max'].map(col => (
              <SortButton
                key={col}
                label={col.charAt(0).toUpperCase() + col.slice(1)}
                active={sortCol === col}
                dir={sortDir}
                onClick={() => handleSort(col)}
              />
            ))}
          </div>
        </div>

        <div className="overflow-x-auto rounded-xl border border-slate-200 shadow-sm">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                <th className="px-4 py-3 text-left font-semibold text-slate-600 w-8">#</th>
                <th className="px-4 py-3 text-left font-semibold text-slate-600">Provider</th>
                <th className="px-4 py-3 text-right font-semibold text-slate-600 cursor-pointer hover:text-slate-900" onClick={() => handleSort('min')}>
                  Min / mo {sortCol === 'min' ? (sortDir === 'asc' ? '↑' : '↓') : ''}
                </th>
                <th className="px-4 py-3 font-semibold text-slate-600 min-w-[120px]"></th>
                <th className="px-4 py-3 text-right font-semibold text-slate-600 cursor-pointer hover:text-slate-900" onClick={() => handleSort('typical')}>
                  Typical / mo {sortCol === 'typical' ? (sortDir === 'asc' ? '↑' : '↓') : ''}
                </th>
                <th className="px-4 py-3 text-right font-semibold text-slate-600 cursor-pointer hover:text-slate-900" onClick={() => handleSort('max')}>
                  Max / mo {sortCol === 'max' ? (sortDir === 'asc' ? '↑' : '↓') : ''}
                </th>
                <th className="px-4 py-3 text-right font-semibold text-slate-600">vs. priciest</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {summaryRows.map((p, i) => {
                const d = p.data
                const priciest = Math.max(...summaryRows.map(r => r.data.min ?? 0))
                const savings = priciest - (d.min ?? 0)
                const isCheapest = p.key === cheapestKey
                return (
                  <tr key={p.key} className={isCheapest ? 'bg-green-50' : i % 2 === 0 ? 'bg-white' : 'bg-slate-50/50'}>
                    <td className="px-4 py-3 text-slate-400 text-xs font-medium">{i + 1}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: p.color }} />
                        <span className="font-bold text-slate-800">{p.label}</span>
                        {isCheapest && (
                          <span className="text-xs font-semibold bg-green-100 text-green-700 border border-green-300 px-1.5 py-0.5 rounded-full">
                            Best Value
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right font-bold text-slate-900">${d.min.toFixed(0)}</td>
                    <td className="px-4 py-3">
                      <CostBar value={d.min} max={maxMin} />
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-700">${d.typical.toFixed(0)}</td>
                    <td className="px-4 py-3 text-right text-slate-600">${d.max.toFixed(0)}</td>
                    <td className="px-4 py-3 text-right">
                      {savings > 0
                        ? <span className="text-xs font-semibold text-green-700 bg-green-50 border border-green-200 px-1.5 py-0.5 rounded-full">
                            save ${savings.toFixed(0)}
                          </span>
                        : <span className="text-xs text-slate-400">—</span>
                      }
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* ── TABLE 2: Per-Service Breakdown Matrix ── */}
      {detectedServices.length > 0 && (
        <section>
          <h3 className="text-sm font-semibold text-slate-700 mb-3">
            Per-service comparison
            <span className="ml-2 text-xs font-normal text-slate-400">— managed service name + minimum monthly cost per provider</span>
          </h3>

          <div className="overflow-x-auto rounded-xl border border-slate-200 shadow-sm">
            <table className="min-w-full text-sm">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200">
                  <th className="px-4 py-3 text-left font-semibold text-slate-600 sticky left-0 bg-slate-50 z-10 min-w-[140px]">
                    Service
                  </th>
                  <th className="px-4 py-3 text-left font-semibold text-slate-600 whitespace-nowrap">Type</th>
                  {visibleProviders.map(p => (
                    <th key={p.key} className="px-4 py-3 text-right font-semibold whitespace-nowrap" style={{ color: p.color }}>
                      {p.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {detectedServices.map((s, si) => {
                  // find cheapest provider for this row
                  const mins = visibleProviders.map(p => ({
                    key: p.key,
                    min: s.cloud_mappings[p.key]?.monthly_cost.min ?? Infinity,
                  }))
                  const cheapest = mins.reduce((a, b) => a.min < b.min ? a : b).key

                  return (
                    <tr key={s.docker_name} className={si % 2 === 0 ? 'bg-white' : 'bg-slate-50/50'}>
                      {/* Service name + image */}
                      <td className="px-4 py-3 sticky left-0 bg-inherit z-10">
                        <p className="font-semibold text-slate-900 leading-snug">{s.docker_name}</p>
                        <p className="text-xs text-slate-400 font-mono mt-0.5 truncate max-w-[130px]">{s.docker_image}</p>
                      </td>
                      {/* Category */}
                      <td className="px-4 py-3">
                        <span className="text-xs bg-slate-100 text-slate-600 border border-slate-200 rounded-full px-2 py-0.5 whitespace-nowrap">
                          {s.category}
                        </span>
                      </td>
                      {/* Provider cells */}
                      {visibleProviders.map(p => {
                        const m = s.cloud_mappings[p.key]
                        const isBest = p.key === cheapest && m
                        return (
                          <td key={p.key} className={`px-4 py-3 text-right align-top ${isBest ? 'bg-green-50' : ''}`}>
                            {m ? (
                              <div>
                                <p className="font-semibold text-slate-800 text-xs leading-snug">{m.name}</p>
                                {m.min_tier && (
                                  <p className="text-xs text-slate-400 italic mt-0.5 leading-snug">{m.min_tier}</p>
                                )}
                                <p className={`text-sm font-bold mt-1 ${isBest ? 'text-green-700' : 'text-slate-700'}`}>
                                  ${m.monthly_cost.min.toFixed(0)}
                                  <span className="text-xs font-normal text-slate-400">/mo</span>
                                  {isBest && <span className="ml-1 text-xs">✓</span>}
                                </p>
                              </div>
                            ) : (
                              <span className="text-slate-300 text-xs">—</span>
                            )}
                          </td>
                        )
                      })}
                    </tr>
                  )
                })}

                {/* Totals row */}
                <tr className="bg-slate-100 border-t-2 border-slate-300 font-semibold">
                  <td className="px-4 py-3 sticky left-0 bg-slate-100 z-10 text-slate-700" colSpan={2}>
                    Total minimum / mo
                  </td>
                  {visibleProviders.map(p => {
                    const total = detectedServices.reduce((sum, s) => sum + (s.cloud_mappings[p.key]?.monthly_cost.min ?? 0), 0)
                    const allTotals = visibleProviders.map(vp =>
                      detectedServices.reduce((sum, s) => sum + (s.cloud_mappings[vp.key]?.monthly_cost.min ?? 0), 0)
                    )
                    const cheapestTotal = Math.min(...allTotals)
                    const isCheapestTotal = Math.abs(total - cheapestTotal) < 0.01
                    return (
                      <td key={p.key} className={`px-4 py-3 text-right text-base ${isCheapestTotal ? 'text-green-700 bg-green-50' : 'text-slate-800'}`}>
                        ${total.toFixed(0)}
                        {isCheapestTotal && <span className="ml-1 text-xs">✓</span>}
                      </td>
                    )
                  })}
                </tr>
              </tbody>
            </table>
          </div>
          <p className="mt-2 text-xs text-slate-400">
            ✓ = cheapest option for that row &nbsp;·&nbsp; costs are approximate USD estimates for minimum/entry-level tiers &nbsp;·&nbsp; actual pricing depends on region, usage, and commitments.
          </p>
        </section>
      )}
    </div>
  )
}
