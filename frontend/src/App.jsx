import { useState, useEffect } from 'react'
import Header from './components/Header'
import FileUpload from './components/FileUpload'
import AnalysisResults from './components/AnalysisResults'
import NFRAdvisorPage from './components/NFRAdvisorPage'
import HistoryPanel from './components/HistoryPanel'
import ADRPage from './components/ADRPage'
import CostEstimatorPage from './components/CostEstimatorPage'
import MigrationReadinessPage from './components/MigrationReadinessPage'
import SecurityCheckerPage from './components/SecurityCheckerPage'
import APIValidatorPage from './components/APIValidatorPage'
import IaCLinterPage from './components/IaCLinterPage'
import ObservabilityPage from './components/ObservabilityPage'
import TeamTopologyPage from './components/TeamTopologyPage'
import DRPlannerPage from './components/DRPlannerPage'
import VulnScannerPage from './components/VulnScannerPage'
import RunbookPage from './components/RunbookPage'
import PortabilityScorerPage from './components/PortabilityScorerPage'
import HelpPage from './components/HelpPage'
import { useAnalysisHistory } from './hooks/useAnalysisHistory'
import { analyzeCompose } from './api'

const NAV_GROUPS = [
  {
    label: 'Analysis',
    color: 'indigo',
    modes: [
      { id: 'compose',      label: '🔍 Compose Analyzer' },
      { id: 'migration',    label: '🚀 Migration Readiness' },
      { id: 'portability',  label: '🌐 Portability Scorer' },
      { id: 'vuln',         label: '🛡 Vuln Scanner' },
    ],
  },
  {
    label: 'Advisor',
    color: 'sky',
    modes: [
      { id: 'nfr',           label: '🧠 NFR Advisor' },
      { id: 'cost',          label: '💰 Cost Estimator' },
      { id: 'observability', label: '📊 Observability' },
      { id: 'dr',            label: '♻️ DR Planner' },
    ],
  },
  {
    label: 'Security',
    color: 'red',
    modes: [
      { id: 'security', label: '🔒 Security Checker' },
      { id: 'iac',      label: '📋 IaC Linter' },
    ],
  },
  {
    label: 'Dev Tools',
    color: 'emerald',
    modes: [
      { id: 'adr',         label: '📝 ADR Generator' },
      { id: 'apivalidator',label: '✅ API Validator' },
      { id: 'topology',    label: '👥 Team Topology' },
      { id: 'runbook',     label: '📚 Runbook Generator' },
    ],
  },
  {
    label: '',
    color: 'slate',
    modes: [
      { id: 'help', label: '❓ Help & Tutorial' },
    ],
  },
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

      <div className="flex flex-1 overflow-hidden">
        {/* ── Vertical sidebar nav ── */}
        <aside className="w-56 shrink-0 bg-white dark:bg-slate-800 border-r border-slate-200 dark:border-slate-700 flex flex-col overflow-y-auto sticky top-0 h-[calc(100vh-64px)]">
          <nav className="flex-1 px-3 py-4 space-y-5">
            {NAV_GROUPS.map(group => (
              <div key={group.label}>
                <p className="px-2 mb-1 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
                  {group.label}
                </p>
                <div className="space-y-0.5">
                  {group.modes.map(m => (
                    <button
                      key={m.id}
                      onClick={() => handleModeChange(m.id)}
                      className={`w-full text-left px-3 py-2 text-sm rounded-lg transition-colors ${
                        mode === m.id
                          ? 'bg-indigo-600 text-white font-medium'
                          : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700'
                      }`}
                    >
                      {m.label}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </nav>
        </aside>

        {/* ── Main content ── */}
        <div className="flex-1 flex flex-col min-w-0 overflow-y-auto">
      <main className="flex-1 w-full px-6 py-8 max-w-6xl mx-auto">
        {/* ── Compose Analyzer mode ── */}
        {mode === 'compose' && (
          !result ? (
            <div className="max-w-2xl mx-auto">
              <div className="text-center mb-8">
                <h2 className="text-2xl font-bold text-slate-800 dark:text-slate-100">Analyse Your Docker Compose</h2>
                <p className="mt-2 text-slate-500 dark:text-slate-400">
                  Upload a <code className="bg-slate-100 px-1.5 py-0.5 rounded text-sm">docker-compose.yml</code> file
                  to instantly map your services to managed cloud equivalents across AWS, Azure, GCP and more —
                  including cost estimates and gap analysis.
                </p>
              </div>

              <FileUpload onUpload={handleUpload} loading={loading} />

              {error && (
                <div className="mt-4 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-xl px-4 py-3 text-sm text-red-700 dark:text-red-400">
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
                  <div key={title} className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-5 text-center">
                    <div className="text-3xl mb-2">{icon}</div>
                    <h3 className="font-semibold text-slate-800 dark:text-slate-100 mb-1">{title}</h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">{desc}</p>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <AnalysisResults result={result} onReset={handleReset} />
          )
        )}

        {/* ── NFR Advisor mode ── */}
        {mode === 'nfr'           && <NFRAdvisorPage />}
        {mode === 'adr'           && <ADRPage />}
        {mode === 'cost'          && <CostEstimatorPage />}
        {mode === 'migration'     && <MigrationReadinessPage />}
        {mode === 'security'      && <SecurityCheckerPage />}
        {mode === 'apivalidator'  && <APIValidatorPage />}
        {mode === 'iac'           && <IaCLinterPage />}
        {mode === 'observability' && <ObservabilityPage />}
        {mode === 'topology'      && <TeamTopologyPage />}
        {mode === 'dr'            && <DRPlannerPage />}
        {mode === 'vuln'          && <VulnScannerPage />}
        {mode === 'runbook'       && <RunbookPage />}
        {mode === 'portability'   && <PortabilityScorerPage />}
        {mode === 'help'          && <HelpPage />}
      </main>

      <footer className="text-center py-4 text-xs text-slate-400 dark:text-slate-500 border-t border-slate-200 dark:border-slate-700">
        Cost figures are approximate estimates. Always verify with your cloud provider's pricing calculator.
      </footer>
        </div>
      </div>
    </div>
  )
}

