import { useState } from 'react'
import { generateRunbook } from '../api'

const CI_TOOLS = ['github-actions', 'gitlab-ci', 'jenkins', 'circleci', 'azure-devops', 'generic']
const GIT_WORKFLOWS = ['trunk-based', 'git-flow', 'generic']

const TAB_LABELS = [
  { id: 'onboarding_guide', label: 'Onboarding' },
  { id: 'deploy_runbook', label: 'Deploy' },
  { id: 'rollback_runbook', label: 'Rollback' },
  { id: 'scaling_runbook', label: 'Scaling' },
  { id: 'incident_runbook', label: 'Incident' },
]

export default function RunbookPage() {
  const [form, setForm] = useState({
    project_name: '',
    compose_text: '',
    service_names_text: '',
    ci_cd_tool: 'github-actions',
    git_workflow: 'trunk-based',
  })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('onboarding_guide')
  const [copied, setCopied] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const service_names = form.service_names_text.split(',').map(s => s.trim()).filter(Boolean)
      const res = await generateRunbook({
        project_name: form.project_name,
        compose_text: form.compose_text || undefined,
        service_names: service_names.length ? service_names : undefined,
        ci_cd_tool: form.ci_cd_tool,
        git_workflow: form.git_workflow,
      })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Generation failed')
    } finally {
      setLoading(false)
    }
  }

  const handleCopy = () => {
    if (result?.[activeTab]) {
      navigator.clipboard.writeText(result[activeTab])
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    }
  }

  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'
  const input = 'w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500'
  const label = 'block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1'

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">Runbook Generator</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Generate onboarding guides, deploy, rollback, scaling, and incident runbooks for your project.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className={label}>Project Name *</label>
          <input required className={input} placeholder="my-platform" value={form.project_name} onChange={e => setForm(f => ({ ...f, project_name: e.target.value }))} />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className={label}>CI/CD Tool</label>
            <select className={input} value={form.ci_cd_tool} onChange={e => setForm(f => ({ ...f, ci_cd_tool: e.target.value }))}>
              {CI_TOOLS.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div>
            <label className={label}>Git Workflow</label>
            <select className={input} value={form.git_workflow} onChange={e => setForm(f => ({ ...f, git_workflow: e.target.value }))}>
              {GIT_WORKFLOWS.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
        </div>
        <div>
          <label className={label}>Service Names (optional, comma-separated)</label>
          <input className={input} placeholder="api, frontend, postgres, redis..." value={form.service_names_text} onChange={e => setForm(f => ({ ...f, service_names_text: e.target.value }))} />
        </div>
        <div>
          <label className={label}>Docker Compose YAML (optional)</label>
          <textarea rows={5} className={`${input} font-mono text-xs`} placeholder="Paste docker-compose.yml to auto-detect services..." value={form.compose_text} onChange={e => setForm(f => ({ ...f, compose_text: e.target.value }))} />
        </div>
        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Generating…' : 'Generate Runbooks'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className={card}>
          <div className="flex gap-1 border-b border-slate-200 dark:border-slate-700 mb-4 -mx-6 px-6 overflow-x-auto">
            {TAB_LABELS.map(t => (
              <button key={t.id} onClick={() => setActiveTab(t.id)}
                className={`px-4 py-2 text-sm font-medium whitespace-nowrap border-b-2 transition-colors ${activeTab === t.id ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400' : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'}`}>
                {t.label}
              </button>
            ))}
          </div>

          <div className="flex justify-end mb-2">
            <button onClick={handleCopy} className="text-sm text-indigo-600 dark:text-indigo-400 hover:underline">
              {copied ? 'Copied!' : 'Copy Markdown'}
            </button>
          </div>

          <pre className="text-xs bg-slate-50 dark:bg-slate-900 rounded-lg p-4 overflow-auto max-h-[500px] text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
            {result[activeTab] || 'No content for this section.'}
          </pre>
        </div>
      )}
    </div>
  )
}
