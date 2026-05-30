import { useState } from 'react'
import { assessMigration } from '../api'

const STRATEGIES = ['lift-and-shift', 're-platform', 're-architect']
const PROVIDERS = ['aws', 'azure', 'gcp', 'digitalocean', 'oracle', 'ibm', 'linode']

const RISK_COLORS = { low: 'bg-green-100 text-green-700', medium: 'bg-yellow-100 text-yellow-800', high: 'bg-red-100 text-red-700' }

export default function MigrationReadinessPage() {
  const [form, setForm] = useState({
    compose_text: '',
    target_provider: 'aws',
    strategy: 're-platform',
    team_size: 5,
    team_expertise: 'mid',
  })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await assessMigration(form)
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Assessment failed')
    } finally {
      setLoading(false)
    }
  }

  const input = 'w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500'
  const label = 'block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1'
  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'
  const scoreColor = result ? (result.readiness_score >= 70 ? 'text-green-500' : result.readiness_score >= 40 ? 'text-yellow-500' : 'text-red-500') : ''

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">Migration Readiness Assessor</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Assess migration complexity and generate a phased plan for moving to the cloud.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className={label}>Docker Compose YAML *</label>
          <textarea required rows={6} className={`${input} font-mono text-xs`} placeholder="Paste your docker-compose.yml..." value={form.compose_text} onChange={e => setForm(f => ({ ...f, compose_text: e.target.value }))} />
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div>
            <label className={label}>Target Provider</label>
            <select className={input} value={form.target_provider} onChange={e => setForm(f => ({ ...f, target_provider: e.target.value }))}>
              {PROVIDERS.map(p => <option key={p} value={p}>{p.toUpperCase()}</option>)}
            </select>
          </div>
          <div>
            <label className={label}>Strategy</label>
            <select className={input} value={form.strategy} onChange={e => setForm(f => ({ ...f, strategy: e.target.value }))}>
              {STRATEGIES.map(s => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <div>
            <label className={label}>Team Size</label>
            <input type="number" min={1} className={input} value={form.team_size} onChange={e => setForm(f => ({ ...f, team_size: +e.target.value }))} />
          </div>
          <div>
            <label className={label}>Team Expertise</label>
            <select className={input} value={form.team_expertise} onChange={e => setForm(f => ({ ...f, team_expertise: e.target.value }))}>
              {['startup', 'junior', 'mid', 'senior', 'enterprise'].map(x => <option key={x} value={x}>{x}</option>)}
            </select>
          </div>
        </div>

        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Assessing…' : 'Assess Migration Readiness'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          <div className={`${card} flex items-center gap-6`}>
            <div className="text-center">
              <div className={`text-5xl font-bold ${scoreColor}`}>{result.readiness_score}</div>
              <div className="text-xs text-slate-500 mt-1">Readiness Score /100</div>
            </div>
            <div className="flex-1">
              <p className="text-sm text-slate-700 dark:text-slate-300 mb-2">{result.summary}</p>
              <div className="flex gap-3 text-sm">
                <span className="text-slate-500">Effort: <strong className="text-slate-700 dark:text-slate-200">{result.estimated_effort_weeks}w</strong></span>
                <span className="text-slate-500">Risk: <strong className={`px-2 py-0.5 rounded text-xs ${RISK_COLORS[result.overall_risk] || ''}`}>{result.overall_risk}</strong></span>
              </div>
            </div>
          </div>

          {result.services?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Service Assessment</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-700">
                      <th className="pb-2 pr-3">Service</th>
                      <th className="pb-2 pr-3">Target</th>
                      <th className="pb-2 pr-3">Effort</th>
                      <th className="pb-2 pr-3">Risk</th>
                      <th className="pb-2">Notes</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.services.map((svc, i) => (
                      <tr key={i} className="border-b border-slate-100 dark:border-slate-700/50">
                        <td className="py-2 pr-3 font-medium text-slate-800 dark:text-slate-200">{svc.service_name}</td>
                        <td className="py-2 pr-3 text-slate-600 dark:text-slate-400">{svc.target_service}</td>
                        <td className="py-2 pr-3 text-slate-600 dark:text-slate-400">{svc.effort_days}d</td>
                        <td className="py-2 pr-3"><span className={`px-2 py-0.5 rounded text-xs font-medium ${RISK_COLORS[svc.risk] || ''}`}>{svc.risk}</span></td>
                        <td className="py-2 text-slate-500 dark:text-slate-400 text-xs">{svc.notes}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {result.phases?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Migration Phases</h3>
              <div className="space-y-3">
                {result.phases.map((phase, i) => (
                  <div key={i} className="border border-slate-200 dark:border-slate-700 rounded-lg p-4">
                    <div className="flex items-center gap-2 mb-2">
                      <span className="w-6 h-6 rounded-full bg-indigo-600 text-white text-xs flex items-center justify-center font-bold">{i + 1}</span>
                      <h4 className="font-medium text-slate-800 dark:text-slate-200">{phase.name}</h4>
                      <span className="ml-auto text-xs text-slate-500">{phase.duration_weeks}w</span>
                    </div>
                    <p className="text-sm text-slate-600 dark:text-slate-400 mb-2">{phase.description}</p>
                    {phase.tasks?.length > 0 && (
                      <ul className="text-xs text-slate-500 dark:text-slate-400 space-y-1">
                        {phase.tasks.map((t, j) => <li key={j} className="flex gap-1"><span>•</span>{t}</li>)}
                      </ul>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
