const PRIORITY_META = {
  Critical: { cls: 'bg-red-100 text-red-700 border-red-300',    dot: 'bg-red-500' },
  High:     { cls: 'bg-orange-100 text-orange-700 border-orange-300', dot: 'bg-orange-500' },
  Medium:   { cls: 'bg-yellow-100 text-yellow-700 border-yellow-300', dot: 'bg-yellow-500' },
  Low:      { cls: 'bg-slate-100 text-slate-600 border-slate-300',   dot: 'bg-slate-400' },
}

const PROVIDER_META = {
  aws:          { label: 'AWS',          color: '#FF9900' },
  azure:        { label: 'Azure',        color: '#0078D4' },
  gcp:          { label: 'GCP',          color: '#34A853' },
  digitalocean: { label: 'DigitalOcean', color: '#0080FF' },
  oracle:       { label: 'Oracle',       color: '#F80000' },
  ibm:          { label: 'IBM',          color: '#1261FE' },
  linode:       { label: 'Linode',       color: '#02B159' },
}

const PRIORITY_ORDER = { Critical: 0, High: 1, Medium: 2, Low: 3 }

export default function MissingServicesPanel({ missingServices, selectedProviders }) {
  if (!missingServices.length) {
    return (
      <div className="text-center py-10 text-slate-400">
        <p className="text-lg">✅ No critical gaps detected!</p>
      </div>
    )
  }

  // Determine which providers to show as columns
  const allProviderKeys = Object.keys(PROVIDER_META)
  const visibleKeys = selectedProviders
    ? allProviderKeys.filter(k => selectedProviders.includes(k))
    : allProviderKeys

  // Sort by priority
  const sorted = [...missingServices].sort(
    (a, b) => (PRIORITY_ORDER[a.priority] ?? 9) - (PRIORITY_ORDER[b.priority] ?? 9)
  )

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200 shadow-sm">
      <table className="min-w-full text-sm">
        <thead>
          <tr className="bg-slate-50 border-b border-slate-200">
            <th className="px-4 py-3 text-left font-semibold text-slate-600 sticky left-0 bg-slate-50 z-10 min-w-[160px]">
              Service
            </th>
            <th className="px-4 py-3 text-left font-semibold text-slate-600 whitespace-nowrap">Category</th>
            <th className="px-4 py-3 text-left font-semibold text-slate-600">Priority</th>
            <th className="px-4 py-3 text-left font-semibold text-slate-600 max-w-[260px]">Why needed</th>
            {visibleKeys.map(k => {
              const meta = PROVIDER_META[k]
              return (
                <th key={k} className="px-4 py-3 text-right font-semibold whitespace-nowrap" style={{ color: meta.color }}>
                  {meta.label}
                </th>
              )
            })}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {sorted.map((svc, si) => {
            // find cheapest visible provider for this service
            const opts = visibleKeys
              .map(k => ({ k, min: svc.cloud_options[k]?.monthly_cost.min ?? Infinity }))
              .filter(x => x.min < Infinity)
            const cheapestKey = opts.length
              ? opts.reduce((a, b) => a.min < b.min ? a : b).k
              : null

            const pm = PRIORITY_META[svc.priority] ?? PRIORITY_META.Low

            return (
              <tr key={svc.service_name} className={si % 2 === 0 ? 'bg-white' : 'bg-slate-50/50'}>
                {/* Service name */}
                <td className="px-4 py-3 sticky left-0 bg-inherit z-10">
                  <p className="font-bold text-slate-900 leading-snug">{svc.service_name}</p>
                </td>
                {/* Category */}
                <td className="px-4 py-3">
                  <span className="text-xs bg-slate-100 text-slate-600 border border-slate-200 rounded-full px-2 py-0.5 whitespace-nowrap">
                    {svc.category}
                  </span>
                </td>
                {/* Priority badge */}
                <td className="px-4 py-3">
                  <span className={`inline-flex items-center gap-1.5 text-xs font-semibold border rounded-full px-2 py-0.5 ${pm.cls}`}>
                    <span className={`w-1.5 h-1.5 rounded-full ${pm.dot}`} />
                    {svc.priority}
                  </span>
                </td>
                {/* Reason */}
                <td className="px-4 py-3 text-xs text-slate-500 leading-relaxed max-w-[260px]">
                  {svc.reason}
                </td>
                {/* Provider cells */}
                {visibleKeys.map(k => {
                  const opt = svc.cloud_options[k]
                  const isBest = k === cheapestKey
                  return (
                    <td key={k} className={`px-4 py-3 text-right align-top ${isBest ? 'bg-green-50' : ''}`}>
                      {opt ? (
                        <div>
                          <p className="font-semibold text-slate-800 text-xs leading-snug">{opt.name}</p>
                          <p className={`text-sm font-bold mt-0.5 ${isBest ? 'text-green-700' : 'text-slate-700'}`}>
                            ${opt.monthly_cost.min.toFixed(0)}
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
        </tbody>
      </table>
      <p className="px-4 py-2 text-xs text-slate-400 border-t border-slate-100 bg-slate-50">
        ✓ = cheapest option for that row &nbsp;·&nbsp; costs are entry-level tier estimates in USD/mo
      </p>
    </div>
  )
}
