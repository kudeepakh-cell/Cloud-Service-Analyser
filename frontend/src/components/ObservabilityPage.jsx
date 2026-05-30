import { useState } from 'react'
import { recommendObservability } from '../api'

const PROVIDERS = ['aws', 'azure', 'gcp', 'generic']
const EXPERTISE = ['startup', 'junior', 'mid', 'senior', 'enterprise']

export default function ObservabilityPage() {
  const [form, setForm] = useState({
    monthly_budget_usd: 100,
    team_size: 5,
    team_expertise: 'mid',
    provider: 'generic',
    services: [],
  })
  const [servicesText, setServicesText] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [expanded, setExpanded] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const services = servicesText.split(',').map(s => s.trim()).filter(Boolean)
      const res = await recommendObservability({ ...form, services })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Recommendation failed')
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
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">Observability Recommender</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Get a tailored observability stack recommendation based on your budget and team profile.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div>
            <label className={label}>Monthly Budget (USD)</label>
            <input type="number" min={0} className={input} value={form.monthly_budget_usd} onChange={e => setForm(f => ({ ...f, monthly_budget_usd: +e.target.value }))} />
          </div>
          <div>
            <label className={label}>Team Size</label>
            <input type="number" min={1} className={input} value={form.team_size} onChange={e => setForm(f => ({ ...f, team_size: +e.target.value }))} />
          </div>
          <div>
            <label className={label}>Expertise Level</label>
            <select className={input} value={form.team_expertise} onChange={e => setForm(f => ({ ...f, team_expertise: e.target.value }))}>
              {EXPERTISE.map(x => <option key={x} value={x}>{x}</option>)}
            </select>
          </div>
          <div>
            <label className={label}>Cloud Provider</label>
            <select className={input} value={form.provider} onChange={e => setForm(f => ({ ...f, provider: e.target.value }))}>
              {PROVIDERS.map(p => <option key={p} value={p}>{p.toUpperCase()}</option>)}
            </select>
          </div>
        </div>
        <div>
          <label className={label}>Services (comma-separated, optional)</label>
          <input className={input} placeholder="postgres, redis, nginx, node-app" value={servicesText} onChange={e => setServicesText(e.target.value)} />
        </div>
        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Analysing…' : 'Get Recommendations'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          {result.recommended_stack && (
            <div className={`${card} border-2 border-indigo-500`}>
              <div className="flex items-center gap-2 mb-2">
                <span className="text-xs bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full font-semibold">Recommended</span>
                <h3 className="font-semibold text-slate-900 dark:text-white">{result.recommended_stack.name}</h3>
                <span className="ml-auto font-bold text-slate-900 dark:text-white">${result.recommended_stack.total_monthly_cost}/mo</span>
              </div>
              <div className="flex flex-wrap gap-2 mb-3">
                {result.recommended_stack.tools?.map((t, i) => (
                  <span key={i} className="px-2 py-0.5 text-xs bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 rounded">{t.name}</span>
                ))}
              </div>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <p className="font-medium text-green-700 dark:text-green-400 mb-1">Pros</p>
                  <ul className="space-y-1">{result.recommended_stack.pros?.map((p, i) => <li key={i} className="text-slate-600 dark:text-slate-400">✓ {p}</li>)}</ul>
                </div>
                <div>
                  <p className="font-medium text-red-600 dark:text-red-400 mb-1">Cons</p>
                  <ul className="space-y-1">{result.recommended_stack.cons?.map((c, i) => <li key={i} className="text-slate-600 dark:text-slate-400">✗ {c}</li>)}</ul>
                </div>
              </div>
            </div>
          )}

          <div className={card}>
            <h3 className="font-semibold text-slate-900 dark:text-white mb-3">All Stack Options</h3>
            <div className="space-y-2">
              {result.all_stacks?.map((stack, i) => (
                <div key={i} className="border border-slate-200 dark:border-slate-700 rounded-lg overflow-hidden">
                  <button className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors"
                    onClick={() => setExpanded(expanded === i ? null : i)}>
                    <span className="text-sm font-medium text-slate-800 dark:text-slate-200">{stack.name}</span>
                    <div className="flex items-center gap-3">
                      <span className="text-sm text-slate-500">${stack.total_monthly_cost}/mo</span>
                      <span className="text-xs text-slate-400">{expanded === i ? '▲' : '▼'}</span>
                    </div>
                  </button>
                  {expanded === i && (
                    <div className="px-4 pb-4 border-t border-slate-200 dark:border-slate-700 pt-3">
                      <div className="flex flex-wrap gap-2 mb-2">
                        {stack.tools?.map((t, j) => <span key={j} className="px-2 py-0.5 text-xs bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 rounded">{t.name}</span>)}
                      </div>
                      <div className="grid grid-cols-2 gap-3 text-xs">
                        <ul className="space-y-1">{stack.pros?.map((p, j) => <li key={j} className="text-green-700 dark:text-green-400">✓ {p}</li>)}</ul>
                        <ul className="space-y-1">{stack.cons?.map((c, j) => <li key={j} className="text-red-600 dark:text-red-400">✗ {c}</li>)}</ul>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {result.compose_snippet && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Self-Hosted Compose Snippet</h3>
              <pre className="text-xs bg-slate-50 dark:bg-slate-900 rounded-lg p-4 overflow-auto max-h-72 text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
                {result.compose_snippet}
              </pre>
              <button onClick={() => navigator.clipboard.writeText(result.compose_snippet)} className="mt-2 text-sm text-indigo-600 dark:text-indigo-400 hover:underline">Copy YAML</button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
