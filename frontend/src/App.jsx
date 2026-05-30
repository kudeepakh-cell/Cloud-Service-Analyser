import { useState, useEffect } from 'react'
import Header from './components/Header'
import FileUpload from './components/FileUpload'
import AnalysisResults from './components/AnalysisResults'
import NFRAdvisorPage from './components/NFRAdvisorPage'
import HistoryPanel from './components/HistoryPanel'
import { useAnalysisHistory } from './hooks/useAnalysisHistory'
import { analyzeCompose } from './api'

const MODES = [
  { id: 'compose', label: '🔍 Compose Analyzer', desc: 'Upload a docker-compose.yml to compare cloud costs' },
  { id: 'nfr',     label: '🧠 NFR Advisor',      desc: 'Define requirements → get provider recommendations + DevOps scripts' },
]

export default function App() {
  const [mode, setMode] = useState('compose')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [darkMode, setDarkMode] = useState(() => {
    return localStorage.getItem('darkMode') === 'true'
  })
  const { history, addEntry, removeEntry, clearHistory } = useAnalysisHistory()

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
    localStorage.setItem('darkMode', darkMode)
  }, [darkMode])

  async function handleUpload(file) {
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const data = await analyzeCompose(file)
      setResult(data)
      addEntry(data)
    } catch (err) {
      const detail = err.response?.data?.detail
      setError(detail || 'An unexpected error occurred. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  function handleReset() {
    setResult(null)
    setError(null)
  }

  function handleModeChange(newMode) {
    setMode(newMode)
    handleReset()
  }

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-900 transition-colors">
      <Header darkMode={darkMode} onToggleDark={() => setDarkMode(d => !d)} />

      {/* Mode switcher */}
      <div className="border-b border-slate-200 bg-white sticky top-0 z-20 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex gap-1 py-2">
          {MODES.map(m => (
            <button
              key={m.id}
              onClick={() => handleModeChange(m.id)}
              className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors ${
                mode === m.id
                  ? 'bg-sky-600 text-white'
                  : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-8">
        {/* ── Compose Analyzer mode ── */}
        {mode === 'compose' && (
          !result ? (
            <div className="max-w-2xl mx-auto">
              <div className="text-center mb-8">
                <h2 className="text-2xl font-bold text-slate-800">Analyse Your Docker Compose</h2>
                <p className="mt-2 text-slate-500">
                  Upload a <code className="bg-slate-100 px-1.5 py-0.5 rounded text-sm">docker-compose.yml</code> file
                  to instantly map your services to managed cloud equivalents across AWS, Azure, GCP and more —
                  including cost estimates and gap analysis.
                </p>
              </div>

              <FileUpload onUpload={handleUpload} loading={loading} />

              {error && (
                <div className="mt-4 bg-red-50 border border-red-200 rounded-xl px-4 py-3 text-sm text-red-700">
                  <span className="font-semibold">Error: </span>{error}
                </div>
              )}

              <HistoryPanel
                history={history}
                onRestore={(r) => setResult(r)}
                onRemove={removeEntry}
                onClear={clearHistory}
              />

              <div className="mt-10 grid grid-cols-1 sm:grid-cols-3 gap-4">
                {[
                  { icon: '🔍', title: 'Service Detection', desc: 'Identifies databases, caches, queues, proxies, monitoring tools, and more.' },
                  { icon: '💰', title: 'Cost Comparison',   desc: 'Side-by-side estimates for 7 providers with min/typical/max ranges.' },
                  { icon: '⚠️', title: 'Gap Analysis',      desc: 'Highlights missing services: load balancers, secrets, CDN, WAF, backups.' },
                ].map(({ icon, title, desc }) => (
                  <div key={title} className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 text-center">
                    <div className="text-3xl mb-2">{icon}</div>
                    <h3 className="font-semibold text-slate-800 mb-1">{title}</h3>
                    <p className="text-xs text-slate-500 leading-relaxed">{desc}</p>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <AnalysisResults result={result} onReset={handleReset} />
          )
        )}

        {/* ── NFR Advisor mode ── */}
        {mode === 'nfr' && <NFRAdvisorPage />}
      </main>

      <footer className="text-center py-4 text-xs text-slate-400 border-t border-slate-200">
        Cost figures are approximate estimates. Always verify with your cloud provider's pricing calculator.
      </footer>
    </div>
  )
}

