import { useState } from 'react'
import { scorePortability } from '../api'

const ALL_PROVIDERS = [
  { id: 'aws', label: 'AWS' },
  { id: 'azure', label: 'Azure' },
  { id: 'gcp', label: 'GCP' },
  { id: 'digitalocean', label: 'DigitalOcean' },
  { id: 'oracle', label: 'Oracle Cloud' },
  { id: 'ibm', label: 'IBM Cloud' },
  { id: 'linode', label: 'Linode' },
]

const SCORE_COLORS = {
  5: 'text-green-600 dark:text-green-400',
  4: 'text-green-500 dark:text-green-500',
  3: 'text-yellow-600 dark:text-yellow-400',
  2: 'text-orange-600 dark:text-orange-400',
  1: 'text-red-600 dark:text-red-400',
}

const SCORE_BAR_COLORS = {
  5: 'bg-green-500',
  4: 'bg-green-400',
  3: 'bg-yellow-500',
  2: 'bg-orange-500',
  1: 'bg-red-500',
}

export default function PortabilityScorerPage() {
  const [composeText, setComposeText] = useState('')
  const [selectedProviders, setSelectedProviders] = useState(['aws', 'azure', 'gcp'])
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const toggleProvider = (id) => {
    setSelectedProviders(prev =>
      prev.includes(id) ? prev.filter(p => p !== id) : [...prev, id]
    )
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await scorePortability({
        compose_text: composeText,
        target_providers: selectedProviders,
      })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Scoring failed')
    } finally {
      setLoading(false)
    }
  }

  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'
  const overallColor = result
    ? result.overall_score >= 80 ? 'text-green-500'
      : result.overall_score >= 60 ? 'text-yellow-500'
      : 'text-red-500'
    : ''

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">Portability Scorer</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Score your stack's cloud portability and identify vendor lock-in risks with migration alternatives.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Docker Compose YAML *</label>
          <textarea required rows={8} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            placeholder="Paste your docker-compose.yml here..." value={composeText} onChange={e => setComposeText(e.target.value)} />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Target Providers</label>
          <div className="flex flex-wrap gap-2">
            {ALL_PROVIDERS.map(p => (
              <button key={p.id} type="button" onClick={() => toggleProvider(p.id)}
                className={`px-3 py-1 rounded-lg text-sm font-medium border transition-colors ${selectedProviders.includes(p.id) ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white dark:bg-slate-700 text-slate-600 dark:text-slate-300 border-slate-300 dark:border-slate-600'}`}>
                {p.label}
              </button>
            ))}
          </div>
        </div>

        <button type="submit" disabled={loading || selectedProviders.length === 0} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Scoring…' : 'Score Portability'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          <div className={`${card} flex items-center gap-6`}>
            <div className="text-center">
              <div className={`text-5xl font-bold ${overallColor}`}>{result.overall_score}</div>
              <div className="text-xs text-slate-500 mt-1">Portability Score /100</div>
            </div>
            <div className="flex-1">
              <p className="text-sm text-slate-700 dark:text-slate-300 mb-2">{result.summary}</p>
            </div>
          </div>

          {result.items?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Service Portability Breakdown</h3>
              <div className="space-y-4">
                {result.items.map((item, i) => (
                  <div key={i} className="border border-slate-200 dark:border-slate-700 rounded-lg p-4">
                    <div className="flex items-center gap-3 mb-2">
                      <span className="font-medium text-slate-800 dark:text-slate-200">{item.service}</span>
                      <span className="text-xs text-slate-400 bg-slate-100 dark:bg-slate-700 px-2 py-0.5 rounded">{item.service_type}</span>
                      <div className="ml-auto flex items-center gap-2">
                        <span className={`font-bold text-lg ${SCORE_COLORS[item.portability_score] || ''}`}>{item.portability_score}/5</span>
                      </div>
                    </div>
                    <div className="w-full bg-slate-200 dark:bg-slate-700 rounded-full h-2 mb-3">
                      <div className={`h-2 rounded-full ${SCORE_BAR_COLORS[item.portability_score] || 'bg-slate-400'}`} style={{ width: `${(item.portability_score / 5) * 100}%` }} />
                    </div>
                    {item.lock_in_factors?.length > 0 && (
                      <div className="mb-2">
                        <p className="text-xs font-medium text-red-600 dark:text-red-400 mb-1">Lock-in Factors</p>
                        <div className="flex flex-wrap gap-1">
                          {item.lock_in_factors.map((f, j) => <span key={j} className="text-xs bg-red-50 dark:bg-red-900/30 text-red-700 dark:text-red-300 px-2 py-0.5 rounded">{f}</span>)}
                        </div>
                      </div>
                    )}
                    {item.portable_alternatives?.length > 0 && (
                      <div>
                        <p className="text-xs font-medium text-green-600 dark:text-green-400 mb-1">Portable Alternatives</p>
                        <div className="flex flex-wrap gap-1">
                          {item.portable_alternatives.map((a, j) => <span key={j} className="text-xs bg-green-50 dark:bg-green-900/30 text-green-700 dark:text-green-300 px-2 py-0.5 rounded">{a}</span>)}
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.recommendations?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Recommendations</h3>
              <ul className="space-y-2">
                {result.recommendations.map((r, i) => (
                  <li key={i} className="flex gap-2 text-sm text-slate-700 dark:text-slate-300">
                    <span className="text-indigo-500 mt-0.5 flex-shrink-0">→</span><span>{r}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
