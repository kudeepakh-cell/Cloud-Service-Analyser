import { useState } from 'react'
import { estimateCosts } from '../api'

const PROVIDERS = ['aws', 'azure', 'gcp', 'digitalocean', 'oracle', 'ibm', 'linode']
const PROVIDER_COLORS = {
  aws: 'bg-orange-100 text-orange-700',
  azure: 'bg-blue-100 text-blue-700',
  gcp: 'bg-red-100 text-red-700',
  digitalocean: 'bg-cyan-100 text-cyan-700',
  oracle: 'bg-red-200 text-red-800',
  ibm: 'bg-blue-200 text-blue-900',
  linode: 'bg-green-100 text-green-700',
}

export default function CostEstimatorPage() {
  const [form, setForm] = useState({
    compose_text: '',
    rps: 100,
    concurrent_users: 500,
    data_gb: 50,
    monthly_growth_rate: 0.05,
    providers: ['aws', 'azure', 'gcp'],
  })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const toggleProvider = (p) => {
    setForm(f => ({
      ...f,
      providers: f.providers.includes(p) ? f.providers.filter(x => x !== p) : [...f.providers, p],
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await estimateCosts(form)
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Estimation failed')
    } finally {
      setLoading(false)
    }
  }

  const input = 'w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500'
  const label = 'block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1'
  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">Cost Estimator</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">12-month cloud cost projection based on your docker-compose services and traffic profile.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className={label}>Docker Compose YAML *</label>
          <textarea required rows={6} className={`${input} font-mono text-xs`} placeholder="Paste your docker-compose.yml content here..." value={form.compose_text} onChange={e => setForm(f => ({ ...f, compose_text: e.target.value }))} />
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div>
            <label className={label}>Requests/sec</label>
            <input type="number" min={0} className={input} value={form.rps} onChange={e => setForm(f => ({ ...f, rps: +e.target.value }))} />
          </div>
          <div>
            <label className={label}>Concurrent Users</label>
            <input type="number" min={0} className={input} value={form.concurrent_users} onChange={e => setForm(f => ({ ...f, concurrent_users: +e.target.value }))} />
          </div>
          <div>
            <label className={label}>Data Storage (GB)</label>
            <input type="number" min={0} className={input} value={form.data_gb} onChange={e => setForm(f => ({ ...f, data_gb: +e.target.value }))} />
          </div>
          <div>
            <label className={label}>Monthly Growth %</label>
            <input type="number" step="0.01" min={0} max={1} className={input} value={form.monthly_growth_rate} onChange={e => setForm(f => ({ ...f, monthly_growth_rate: +e.target.value }))} />
          </div>
        </div>

        <div>
          <label className={label}>Providers to compare</label>
          <div className="flex flex-wrap gap-2 mt-1">
            {PROVIDERS.map(p => (
              <button key={p} type="button" onClick={() => toggleProvider(p)}
                className={`px-3 py-1 rounded-full text-sm font-medium border transition-colors ${form.providers.includes(p) ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white dark:bg-slate-700 text-slate-600 dark:text-slate-300 border-slate-300 dark:border-slate-600'}`}>
                {p.toUpperCase()}
              </button>
            ))}
          </div>
        </div>

        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Estimating…' : 'Estimate Costs'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          <div className={`${card} grid grid-cols-2 md:grid-cols-4 gap-4`}>
            {Object.entries(result.baseline_monthly || {}).map(([prov, cost]) => (
              <div key={prov} className="text-center">
                <span className={`inline-block px-2 py-0.5 rounded text-xs font-semibold mb-1 ${PROVIDER_COLORS[prov] || 'bg-slate-100 text-slate-700'}`}>{prov.toUpperCase()}</span>
                <p className="text-2xl font-bold text-slate-900 dark:text-white">${cost.toLocaleString()}</p>
                <p className="text-xs text-slate-500">/ month baseline</p>
              </div>
            ))}
          </div>

          {result.recommendations?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Recommendations</h3>
              <ul className="space-y-2">
                {result.recommendations.map((r, i) => (
                  <li key={i} className="flex gap-2 text-sm text-slate-700 dark:text-slate-300">
                    <span className="text-indigo-500 mt-0.5">→</span><span>{r}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {result.projections?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">12-Month Cost Projection</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-700">
                      <th className="pb-2 pr-4">Month</th>
                      {Object.keys(result.projections[0]?.cost_by_provider || {}).map(p => (
                        <th key={p} className="pb-2 pr-4">{p.toUpperCase()}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.projections.map((row, i) => (
                      <tr key={i} className="border-b border-slate-100 dark:border-slate-700/50">
                        <td className="py-1.5 pr-4 text-slate-700 dark:text-slate-300">{row.month}</td>
                        {Object.entries(row.cost_by_provider || {}).map(([p, cost]) => (
                          <td key={p} className="py-1.5 pr-4 text-slate-700 dark:text-slate-300">${cost.toLocaleString()}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
