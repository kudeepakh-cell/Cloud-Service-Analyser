import { useState } from 'react'
import { mapTeamTopology } from '../api'

const ORG_TYPES = ['startup', 'scaleup', 'enterprise']
const TEAM_TYPES = ['stream-aligned', 'platform', 'enabling', 'complicated-subsystem']
const TYPE_COLORS = {
  'stream-aligned': 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300',
  'platform': 'bg-purple-100 text-purple-700 dark:bg-purple-900/40 dark:text-purple-300',
  'enabling': 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300',
  'complicated-subsystem': 'bg-orange-100 text-orange-700 dark:bg-orange-900/40 dark:text-orange-300',
}
const CLARITY_COLORS = {
  High: 'bg-green-100 text-green-700',
  Medium: 'bg-yellow-100 text-yellow-800',
  Low: 'bg-red-100 text-red-700',
}

export default function TeamTopologyPage() {
  const [servicesText, setServicesText] = useState('postgres, redis, nginx, auth-service, user-service, payment-service, kafka, grafana, api-gateway')
  const [teamNamesText, setTeamNamesText] = useState('')
  const [form, setForm] = useState({ org_type: 'startup', team_size: 20 })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('ownership')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const services = servicesText.split(',').map(s => s.trim()).filter(Boolean)
      const team_names = teamNamesText.split(',').map(s => s.trim()).filter(Boolean)
      const res = await mapTeamTopology({ ...form, services, team_names })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Topology mapping failed')
    } finally {
      setLoading(false)
    }
  }

  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'
  const input = 'w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500'
  const label = 'block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1'

  const TAB_LABELS = [
    { id: 'ownership', label: 'Ownership Map' },
    { id: 'raci', label: 'RACI Table' },
    { id: 'codeowners', label: 'CODEOWNERS' },
    { id: 'recs', label: 'Recommendations' },
  ]

  return (
    <div className="max-w-5xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">Team Topology Mapper</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Map your services to team ownership using Team Topologies patterns and generate RACI and CODEOWNERS files.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className={label}>Services (comma-separated) *</label>
          <input required className={input} value={servicesText} onChange={e => setServicesText(e.target.value)} placeholder="postgres, redis, auth-service, payment-service..." />
        </div>
        <div>
          <label className={label}>Team Names (optional — comma-separated)</label>
          <input className={input} value={teamNamesText} onChange={e => setTeamNamesText(e.target.value)} placeholder="Team Phoenix, Team Kraken, Team Apollo..." />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className={label}>Organisation Type</label>
            <select className={input} value={form.org_type} onChange={e => setForm(f => ({ ...f, org_type: e.target.value }))}>
              {ORG_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div>
            <label className={label}>Total Team Size</label>
            <input type="number" min={1} className={input} value={form.team_size} onChange={e => setForm(f => ({ ...f, team_size: +e.target.value }))} />
          </div>
        </div>
        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Mapping…' : 'Map Team Topology'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          {result.unowned_services?.length > 0 && (
            <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-xl p-4">
              <p className="text-sm font-medium text-yellow-800 dark:text-yellow-300">⚠ Services with unclear ownership: {result.unowned_services.join(', ')}</p>
            </div>
          )}

          <div className={card}>
            <div className="flex gap-1 border-b border-slate-200 dark:border-slate-700 mb-4 -mx-6 px-6 overflow-x-auto">
              {TAB_LABELS.map(t => (
                <button key={t.id} onClick={() => setActiveTab(t.id)}
                  className={`px-4 py-2 text-sm font-medium whitespace-nowrap border-b-2 transition-colors ${activeTab === t.id ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400' : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'}`}>
                  {t.label}
                </button>
              ))}
            </div>

            {activeTab === 'ownership' && (
              <div className="space-y-2">
                {result.ownership_map?.map((o, i) => (
                  <div key={i} className="flex items-center gap-3 p-3 bg-slate-50 dark:bg-slate-700/40 rounded-lg">
                    <span className="font-mono text-sm text-slate-800 dark:text-slate-200 w-40 truncate">{o.service}</span>
                    <span className="text-xs text-slate-500 flex-1">{o.domain}</span>
                    <span className={`text-xs px-2 py-0.5 rounded font-medium ${TYPE_COLORS[o.team_type] || ''}`}>{o.team_type}</span>
                    <span className="text-sm text-slate-700 dark:text-slate-300">{o.suggested_team}</span>
                    <span className={`text-xs px-2 py-0.5 rounded ${CLARITY_COLORS[o.ownership_clarity] || ''}`}>{o.ownership_clarity}</span>
                  </div>
                ))}
              </div>
            )}

            {activeTab === 'raci' && (
              <div>
                <pre className="text-xs bg-slate-50 dark:bg-slate-900 rounded-lg p-4 overflow-auto text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
                  {result.raci_markdown}
                </pre>
                <button onClick={() => navigator.clipboard.writeText(result.raci_markdown)} className="mt-2 text-sm text-indigo-600 dark:text-indigo-400 hover:underline">Copy Markdown</button>
              </div>
            )}

            {activeTab === 'codeowners' && (
              <div>
                <pre className="text-xs bg-slate-50 dark:bg-slate-900 rounded-lg p-4 overflow-auto text-slate-700 dark:text-slate-300 whitespace-pre-wrap font-mono">
                  {result.codeowners_content}
                </pre>
                <button onClick={() => navigator.clipboard.writeText(result.codeowners_content)} className="mt-2 text-sm text-indigo-600 dark:text-indigo-400 hover:underline">Copy CODEOWNERS</button>
              </div>
            )}

            {activeTab === 'recs' && (
              <ul className="space-y-3">
                {result.topology_recommendations?.map((r, i) => (
                  <li key={i} className="flex gap-2 text-sm text-slate-700 dark:text-slate-300">
                    <span className="text-indigo-500 mt-0.5 flex-shrink-0">→</span><span>{r}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
