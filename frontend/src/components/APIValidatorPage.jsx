import { useState } from 'react'
import { validateAPI } from '../api'

const EXAMPLE_SPEC = `openapi: "3.1.0"
info:
  title: My API
  version: "1.0.0"
  description: Example API spec
paths:
  /v1/users:
    get:
      operationId: listUsers
      summary: List all users
      tags: [Users]
      responses:
        "200":
          description: OK
        "400":
          description: Bad request
`

const SEV_COLORS = {
  critical: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-400',
  high: 'bg-orange-100 text-orange-700 dark:bg-orange-900/40 dark:text-orange-400',
  medium: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/40 dark:text-yellow-300',
  low: 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-400',
}

export default function APIValidatorPage() {
  const [specText, setSpecText] = useState(EXAMPLE_SPEC)
  const [prevSpec, setPrevSpec] = useState('')
  const [checkBreaking, setCheckBreaking] = useState(false)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await validateAPI({
        spec_text: specText,
        check_breaking_changes: checkBreaking,
        previous_spec_text: checkBreaking ? prevSpec : undefined,
      })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Validation failed')
    } finally {
      setLoading(false)
    }
  }

  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'
  const input = 'w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500'
  const scoreColor = result ? (result.score >= 80 ? 'text-green-500' : result.score >= 50 ? 'text-yellow-500' : 'text-red-500') : ''

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">API Validator</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Validate OpenAPI/Swagger specs against REST best practices and optionally detect breaking changes.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">OpenAPI / Swagger Spec (YAML or JSON) *</label>
          <textarea required rows={10} className={input} value={specText} onChange={e => setSpecText(e.target.value)} />
        </div>

        <label className="flex items-center gap-2 cursor-pointer">
          <input type="checkbox" checked={checkBreaking} onChange={e => setCheckBreaking(e.target.checked)} className="w-4 h-4 rounded text-indigo-600" />
          <span className="text-sm text-slate-700 dark:text-slate-300">Check for breaking changes vs previous spec</span>
        </label>

        {checkBreaking && (
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Previous Spec Version</label>
            <textarea rows={6} className={input} placeholder="Paste your previous spec here…" value={prevSpec} onChange={e => setPrevSpec(e.target.value)} />
          </div>
        )}

        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Validating…' : 'Validate Spec'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          <div className={`${card} flex items-center gap-6`}>
            <div className="text-center">
              <div className={`text-5xl font-bold ${scoreColor}`}>{result.score}</div>
              <div className="text-xs text-slate-500 mt-1">API Quality /100</div>
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-2">
                <span className={`text-sm font-medium px-2 py-0.5 rounded ${result.is_valid ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                  {result.is_valid ? '✓ Valid' : '✗ Invalid'}
                </span>
              </div>
              <p className="text-sm text-slate-700 dark:text-slate-300">{result.summary}</p>
              <div className="flex flex-wrap gap-2 mt-2">
                {Object.entries(result.stats || {}).filter(([k]) => ['critical','high','medium','low'].includes(k) && result.stats[k] > 0).map(([sev, count]) => (
                  <span key={sev} className={`px-2 py-0.5 rounded text-xs font-semibold ${SEV_COLORS[sev]}`}>{count} {sev}</span>
                ))}
              </div>
            </div>
          </div>

          {result.violations?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Violations ({result.violations.length})</h3>
              <div className="space-y-2">
                {result.violations.map((v, i) => (
                  <div key={i} className="border border-slate-200 dark:border-slate-700 rounded-lg p-3">
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`px-2 py-0.5 rounded text-xs font-semibold ${SEV_COLORS[v.severity]}`}>{v.severity.toUpperCase()}</span>
                      <span className="text-xs font-mono text-slate-400">{v.rule}</span>
                      <span className="text-xs text-slate-500 truncate ml-1">{v.location}</span>
                    </div>
                    <p className="text-sm text-slate-700 dark:text-slate-300">{v.detail}</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">💡 {v.suggestion}</p>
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
