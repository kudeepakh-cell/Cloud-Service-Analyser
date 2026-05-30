import { useState } from 'react'
import { planDR } from '../api'

const PROVIDERS = ['aws', 'azure', 'gcp', 'generic']
const COMPLEXITY_COLORS = {
  Low: 'text-green-600 dark:text-green-400',
  Medium: 'text-yellow-600 dark:text-yellow-400',
  High: 'text-red-600 dark:text-red-400',
}

export default function DRPlannerPage() {
  const [form, setForm] = useState({
    rto_minutes: 60,
    rpo_minutes: 30,
    monthly_budget_usd: 1000,
    provider: 'aws',
  })
  const [servicesText, setServicesText] = useState('postgres, redis, nginx, api-gateway')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [showRunbook, setShowRunbook] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const services = servicesText.split(',').map(s => s.trim()).filter(Boolean)
      const res = await planDR({ ...form, services })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'DR planning failed')
    } finally {
      setLoading(false)
    }
  }

  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'
  const input = 'w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500'
  const label = 'block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1'

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">DR Planner</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Generate a Disaster Recovery plan with strategy, RTO/RPO analysis, chaos tests, and automated runbooks.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className={label}>Services (comma-separated) *</label>
          <input required className={input} value={servicesText} onChange={e => setServicesText(e.target.value)} placeholder="postgres, redis, kafka, api-gateway..." />
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div>
            <label className={label}>RTO Target (min)</label>
            <input type="number" min={0} className={input} value={form.rto_minutes} onChange={e => setForm(f => ({ ...f, rto_minutes: +e.target.value }))} />
          </div>
          <div>
            <label className={label}>RPO Target (min)</label>
            <input type="number" min={0} className={input} value={form.rpo_minutes} onChange={e => setForm(f => ({ ...f, rpo_minutes: +e.target.value }))} />
          </div>
          <div>
            <label className={label}>Monthly Budget (USD)</label>
            <input type="number" min={0} className={input} value={form.monthly_budget_usd} onChange={e => setForm(f => ({ ...f, monthly_budget_usd: +e.target.value }))} />
          </div>
          <div>
            <label className={label}>Provider</label>
            <select className={input} value={form.provider} onChange={e => setForm(f => ({ ...f, provider: e.target.value }))}>
              {PROVIDERS.map(p => <option key={p} value={p}>{p.toUpperCase()}</option>)}
            </select>
          </div>
        </div>
        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Planning…' : 'Generate DR Plan'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          {result.recommended_strategy && (
            <div className={`${card} border-2 border-indigo-500`}>
              <div className="flex items-center gap-2 mb-3">
                <span className="text-xs bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full font-semibold">Recommended Strategy</span>
                <h3 className="font-semibold text-slate-900 dark:text-white">{result.recommended_strategy.name}</h3>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                <div className="text-center p-3 bg-slate-50 dark:bg-slate-700/40 rounded-lg">
                  <div className="font-bold text-slate-900 dark:text-white">{result.recommended_strategy.rto}</div>
                  <div className="text-xs text-slate-500">RTO</div>
                </div>
                <div className="text-center p-3 bg-slate-50 dark:bg-slate-700/40 rounded-lg">
                  <div className="font-bold text-slate-900 dark:text-white">{result.recommended_strategy.rpo}</div>
                  <div className="text-xs text-slate-500">RPO</div>
                </div>
                <div className="text-center p-3 bg-slate-50 dark:bg-slate-700/40 rounded-lg">
                  <div className="font-bold text-slate-900 dark:text-white">${result.recommended_strategy.estimated_monthly_cost}</div>
                  <div className="text-xs text-slate-500">Est. Monthly Cost</div>
                </div>
                <div className="text-center p-3 bg-slate-50 dark:bg-slate-700/40 rounded-lg">
                  <div className={`font-bold ${COMPLEXITY_COLORS[result.recommended_strategy.complexity] || ''}`}>{result.recommended_strategy.complexity}</div>
                  <div className="text-xs text-slate-500">Complexity</div>
                </div>
              </div>
            </div>
          )}

          {result.all_strategies?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Strategy Comparison</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-700">
                      <th className="pb-2 pr-4">Strategy</th>
                      <th className="pb-2 pr-4">RTO</th>
                      <th className="pb-2 pr-4">RPO</th>
                      <th className="pb-2 pr-4">Cost/mo</th>
                      <th className="pb-2">Complexity</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.all_strategies.map((s, i) => (
                      <tr key={i} className="border-b border-slate-100 dark:border-slate-700/50">
                        <td className="py-2 pr-4 font-medium text-slate-800 dark:text-slate-200">{s.name}</td>
                        <td className="py-2 pr-4 text-slate-600 dark:text-slate-400">{s.rto}</td>
                        <td className="py-2 pr-4 text-slate-600 dark:text-slate-400">{s.rpo}</td>
                        <td className="py-2 pr-4 text-slate-600 dark:text-slate-400">${s.estimated_monthly_cost}</td>
                        <td className={`py-2 font-medium ${COMPLEXITY_COLORS[s.complexity] || ''}`}>{s.complexity}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {result.chaos_tests?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Chaos Tests</h3>
              <div className="space-y-2">
                {result.chaos_tests.map((t, i) => (
                  <div key={i} className="flex items-start gap-3 p-3 bg-slate-50 dark:bg-slate-700/40 rounded-lg">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-sm font-medium text-slate-800 dark:text-slate-200">{t.name}</span>
                        <span className="text-xs text-slate-400 bg-slate-200 dark:bg-slate-600 px-2 py-0.5 rounded">{t.tool}</span>
                      </div>
                      <code className="text-xs text-slate-600 dark:text-slate-400 font-mono bg-slate-100 dark:bg-slate-800 px-2 py-1 rounded block">{t.command}</code>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.runbook && (
            <div className={card}>
              <button className="w-full flex items-center justify-between" onClick={() => setShowRunbook(!showRunbook)}>
                <h3 className="font-semibold text-slate-900 dark:text-white">Runbook</h3>
                <span className="text-slate-400">{showRunbook ? '▲' : '▼'}</span>
              </button>
              {showRunbook && (
                <div className="mt-3">
                  <pre className="text-xs bg-slate-50 dark:bg-slate-900 rounded-lg p-4 overflow-auto max-h-96 text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
                    {result.runbook}
                  </pre>
                  <button onClick={() => navigator.clipboard.writeText(result.runbook)} className="mt-2 text-sm text-indigo-600 dark:text-indigo-400 hover:underline">Copy Runbook</button>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
