const PROVIDER_META = {
  aws:          { label: 'AWS',          color: '#FF9900' },
  azure:        { label: 'Azure',        color: '#0078D4' },
  gcp:          { label: 'GCP',          color: '#34A853' },
  digitalocean: { label: 'DigitalOcean', color: '#0080FF' },
  oracle:       { label: 'Oracle',       color: '#F80000' },
  ibm:          { label: 'IBM',          color: '#1261FE' },
  linode:       { label: 'Linode',       color: '#02B159' },
}

export default function ServiceCard({ service, selectedProviders }) {
  const filter = selectedProviders ?? Object.keys(service.cloud_mappings)
  const entries = Object.entries(service.cloud_mappings).filter(([p]) => filter.includes(p))
  const cheapest = entries.length
    ? entries.reduce((best, [prov, info]) =>
        info.monthly_cost.min < (best[1]?.monthly_cost.min ?? Infinity) ? [prov, info] : best
      , ['', null])[0]
    : null

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
      {/* Card header */}
      <div className="px-4 pt-4 pb-3 flex items-start justify-between gap-2 border-b border-slate-100">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <p className="text-xs text-slate-400 font-mono truncate">{service.docker_image}</p>
            {service.image_tag && service.image_tag !== 'latest' && (
              <span className="text-xs font-semibold bg-indigo-50 text-indigo-600 border border-indigo-200 rounded px-1.5 py-0.5 flex-shrink-0">
                v{service.image_tag}
              </span>
            )}
          </div>
          <h3 className="text-sm font-bold text-slate-900 mt-0.5">{service.docker_name}</h3>
          <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">{service.description}</p>
        </div>
        <span className="text-xs font-medium bg-slate-100 text-slate-600 border border-slate-200 rounded-full px-2.5 py-0.5 whitespace-nowrap flex-shrink-0">
          {service.category}
        </span>
      </div>

      {/* Flags row */}
      {(service.has_volumes || service.ports.length > 0 || service.has_sensitive_env || service.resource_limits) && (
        <div className="flex flex-wrap gap-1.5 px-4 py-2 border-b border-slate-100 bg-slate-50/50">
          {service.has_volumes && (
            <span className="text-xs bg-purple-50 text-purple-700 border border-purple-200 rounded-full px-2 py-0.5">💾 Volumes</span>
          )}
          {service.ports.length > 0 && (
            <span className="text-xs bg-sky-50 text-sky-700 border border-sky-200 rounded-full px-2 py-0.5">🔌 {service.ports.join(', ')}</span>
          )}
          {service.has_sensitive_env && (
            <span className="text-xs bg-red-50 text-red-700 border border-red-200 rounded-full px-2 py-0.5">⚠️ Sensitive env vars</span>
          )}
          {service.resource_limits?.cpu && (
            <span className="text-xs bg-amber-50 text-amber-700 border border-amber-200 rounded-full px-2 py-0.5">⚙️ CPU {service.resource_limits.cpu}</span>
          )}
          {service.resource_limits?.memory && (
            <span className="text-xs bg-teal-50 text-teal-700 border border-teal-200 rounded-full px-2 py-0.5">🧠 RAM {service.resource_limits.memory}</span>
          )}
        </div>
      )}

      {/* Provider comparison table */}
      {entries.length === 0 ? (
        <p className="text-xs text-slate-400 text-center py-4">No providers selected.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-100">
                <th className="px-3 py-2 text-left font-semibold text-slate-500">Provider</th>
                <th className="px-3 py-2 text-left font-semibold text-slate-500">Managed Service</th>
                <th className="px-3 py-2 text-left font-semibold text-slate-500 hidden sm:table-cell">Entry Tier</th>
                <th className="px-3 py-2 text-right font-semibold text-slate-500">Min / mo</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {entries.map(([provider, info]) => {
                const meta = PROVIDER_META[provider] ?? { label: provider, color: '#64748b' }
                const isBest = provider === cheapest
                return (
                  <tr key={provider} className={isBest ? 'bg-green-50' : ''}>
                    <td className="px-3 py-2">
                      <div className="flex items-center gap-1.5">
                        <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ background: meta.color }} />
                        <span className="font-bold" style={{ color: meta.color }}>{meta.label}</span>
                        {isBest && (
                          <span className="text-green-700 font-semibold text-xs">✓</span>
                        )}
                      </div>
                    </td>
                    <td className="px-3 py-2 text-slate-700 font-medium leading-snug">{info.name}</td>
                    <td className="px-3 py-2 text-slate-400 italic hidden sm:table-cell leading-snug">{info.min_tier || '—'}</td>
                    <td className={`px-3 py-2 text-right font-bold whitespace-nowrap ${isBest ? 'text-green-700' : 'text-slate-800'}`}>
                      ${info.monthly_cost.min.toFixed(0)}
                      <span className="font-normal text-slate-400">/mo</span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

