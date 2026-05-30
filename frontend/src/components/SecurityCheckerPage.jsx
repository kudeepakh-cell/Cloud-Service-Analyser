import { useState } from 'react'
import { checkSecurity } from '../api'

const SEV_COLORS = {
  critical: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-400',
  high: 'bg-orange-100 text-orange-700 dark:bg-orange-900/40 dark:text-orange-400',
  medium: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/40 dark:text-yellow-300',
  low: 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-400',
}

export default function SecurityCheckerPage() {
  const [composeText, setComposeText] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await checkSecurity({ compose_text: composeText })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Security check failed')
    } finally {
      setLoading(false)
    }
  }

  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'
  const scoreColor = result ? (result.score >= 80 ? 'text-green-500' : result.score >= 50 ? 'text-yellow-500' : 'text-red-500') : ''

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">Security Checker</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Analyse your Docker Compose file for security misconfigurations and compliance gaps.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Docker Compose YAML *</label>
          <textarea required rows={8} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            placeholder="Paste your docker-compose.yml here..." value={composeText} onChange={e => setComposeText(e.target.value)} />
        </div>
        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Checking…' : 'Run Security Check'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          <div className={`${card} flex items-center gap-6`}>
            <div className="text-center">
              <div className={`text-5xl font-bold ${scoreColor}`}>{result.score}</div>
              <div className="text-xs text-slate-500 mt-1">Security Score /100</div>
            </div>
            <div className="flex-1">
              <p className="text-sm text-slate-700 dark:text-slate-300 mb-3">{result.summary}</p>
              <div className="flex flex-wrap gap-2">
                {Object.entries(result.severity_counts || {}).map(([sev, count]) => count > 0 && (
                  <span key={sev} className={`px-2 py-0.5 rounded text-xs font-semibold ${SEV_COLORS[sev]}`}>
                    {count} {sev}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {result.compliance_gaps?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Compliance Gaps</h3>
              <div className="space-y-2">
                {result.compliance_gaps.map((g, i) => (
                  <div key={i} className="flex items-start gap-3 p-3 bg-slate-50 dark:bg-slate-700/50 rounded-lg">
                    <span className="text-xs bg-purple-100 text-purple-700 dark:bg-purple-900/40 dark:text-purple-300 px-2 py-0.5 rounded font-medium whitespace-nowrap mt-0.5">{g.framework}</span>
                    <div>
                      <p className="text-sm font-medium text-slate-800 dark:text-slate-200">{g.control_id}: {g.requirement}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">{g.gap}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.findings?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Findings ({result.findings.length})</h3>
              <div className="space-y-3">
                {result.findings.map((f, i) => (
                  <div key={i} className="border border-slate-200 dark:border-slate-700 rounded-lg p-3">
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`px-2 py-0.5 rounded text-xs font-semibold ${SEV_COLORS[f.severity]}`}>{f.severity.toUpperCase()}</span>
                      <span className="text-xs text-slate-400 font-mono">{f.rule_id}</span>
                      <span className="text-sm font-medium text-slate-800 dark:text-slate-200 ml-1">{f.service}</span>
                    </div>
                    <p className="text-sm text-slate-700 dark:text-slate-300">{f.finding}</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Fix: {f.remediation}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.hardened_compose && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Hardened Compose</h3>
              <pre className="text-xs bg-slate-50 dark:bg-slate-900 rounded-lg p-4 overflow-auto max-h-80 text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
                {result.hardened_compose}
              </pre>
              <button onClick={() => navigator.clipboard.writeText(result.hardened_compose)} className="mt-2 text-sm text-indigo-600 dark:text-indigo-400 hover:underline">Copy YAML</button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
