const PROVIDER_LABELS = {
  aws: 'AWS', azure: 'Azure', gcp: 'GCP',
  digitalocean: 'DigitalOcean', oracle: 'Oracle', ibm: 'IBM', linode: 'Linode',
}

function getProviderCost(service, providerKey) {
  const mapping = service.cloud_mappings?.[providerKey]
  if (!mapping) return null
  return { name: mapping.name, cost: mapping.monthly_cost?.min ?? null }
}

function getMissingProviderCost(svc, providerKey) {
  const pi = svc.cloud_options?.[providerKey]
  if (!pi) return null
  return { name: pi.name, cost: pi.monthly_cost?.min ?? null }
}

export default function ConsolidatedTable({ result, selectedProviders }) {
  const providers = selectedProviders

  // Collect all detected services
  const detected = (result.detected_services || []).map(s => ({
    ...s,
    _type: 'detected',
    _name: s.docker_name,
    _category: s.category,
    _label: s.service_name,
  }))

  // Collect missing services
  const missing = (result.missing_services || []).map(s => ({
    ...s,
    _type: 'missing',
    _name: s.service_name,
    _category: s.category,
    _label: s.service_name,
  }))

  const allServices = [...detected, ...missing]

  // Group by category
  const categories = {}
  for (const s of allServices) {
    const cat = s._category || 'Other'
    if (!categories[cat]) categories[cat] = []
    categories[cat].push(s)
  }

  // Find cheapest cell per service row
  function getCheapestProviderForRow(svc) {
    let minCost = Infinity
    let minProvider = null
    for (const pk of providers) {
      const info = svc._type === 'detected'
        ? getProviderCost(svc, pk)
        : getMissingProviderCost(svc, pk)
      if (info?.cost != null && info.cost < minCost) {
        minCost = info.cost
        minProvider = pk
      }
    }
    return { minProvider, minCost }
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200 shadow-sm">
      <table className="min-w-full text-sm">
        <thead>
          <tr className="bg-slate-800 text-white">
            <th className="sticky left-0 z-10 bg-slate-800 text-left px-4 py-3 font-semibold min-w-[180px]">
              Service
            </th>
            <th className="text-left px-3 py-3 font-semibold text-slate-300 whitespace-nowrap">
              Category
            </th>
            <th className="text-center px-3 py-3 font-semibold text-slate-300 whitespace-nowrap">
              Status
            </th>
            {providers.map(pk => (
              <th key={pk} className="text-center px-3 py-3 font-semibold whitespace-nowrap min-w-[130px]">
                {PROVIDER_LABELS[pk] ?? pk}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Object.entries(categories).map(([cat, services]) => (
            <>
              {/* Category header */}
              <tr key={`cat-${cat}`} className="bg-slate-100">
                <td
                  colSpan={3 + providers.length}
                  className="px-4 py-2 text-xs font-bold uppercase tracking-wide text-slate-500"
                >
                  {cat}
                </td>
              </tr>

              {services.map((svc, idx) => {
                const { minProvider } = getCheapestProviderForRow(svc)
                return (
                  <tr
                    key={`${svc._name}-${idx}`}
                    className={idx % 2 === 0 ? 'bg-white' : 'bg-slate-50'}
                  >
                    {/* Service name */}
                    <td className="sticky left-0 bg-inherit px-4 py-3 font-medium text-slate-800 border-r border-slate-100">
                      <div className="flex items-center gap-2">
                        {svc._type === 'missing' && (
                          <span className="text-orange-400">⚠</span>
                        )}
                        {svc._label}
                        {svc._type === 'detected' && svc.docker_name !== svc._label && (
                          <span className="text-xs text-slate-400 font-normal">
                            ({svc.docker_name})
                          </span>
                        )}
                      </div>
                    </td>

                    {/* Category */}
                    <td className="px-3 py-3 text-slate-500 whitespace-nowrap">
                      {svc._category}
                    </td>

                    {/* Status badge */}
                    <td className="px-3 py-3 text-center">
                      {svc._type === 'detected' ? (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-700">
                          Detected
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-orange-100 text-orange-700">
                          Recommended
                        </span>
                      )}
                    </td>

                    {/* Provider columns */}
                    {providers.map(pk => {
                      const info = svc._type === 'detected'
                        ? getProviderCost(svc, pk)
                        : getMissingProviderCost(svc, pk)

                      const isBest = pk === minProvider && info?.cost != null
                      return (
                        <td
                          key={pk}
                          className={`px-3 py-3 text-center border-l border-slate-100 ${
                            isBest ? 'bg-emerald-50' : ''
                          }`}
                        >
                          {info ? (
                            <div>
                              <div className={`text-xs leading-tight ${isBest ? 'font-semibold text-emerald-700' : 'text-slate-600'}`}>
                                {info.name || '—'}
                              </div>
                              {info.cost != null && (
                                <div className={`text-xs mt-0.5 ${isBest ? 'text-emerald-600 font-bold' : 'text-slate-400'}`}>
                                  {isBest && '✓ '}${info.cost}/mo
                                </div>
                              )}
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
            </>
          ))}
        </tbody>
      </table>

      {allServices.length === 0 && (
        <div className="py-16 text-center text-slate-400">
          No services to display.
        </div>
      )}

      <div className="bg-slate-50 border-t border-slate-200 px-4 py-2 text-xs text-slate-500 flex gap-4">
        <span>
          <span className="inline-block w-3 h-3 rounded-sm bg-emerald-100 border border-emerald-300 mr-1" />
          Cheapest option for that service
        </span>
        <span>
          <span className="text-orange-400 mr-1">⚠</span>
          Recommended but not in your compose file
        </span>
      </div>
    </div>
  )
}
