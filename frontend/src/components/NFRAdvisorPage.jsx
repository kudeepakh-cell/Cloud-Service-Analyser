import { useState } from 'react'
import { analyzeNFR, generateScripts, downloadScriptsZip } from '../api'

// ──────────────────────────────────────────────────────────────────────────────
// Constants
// ──────────────────────────────────────────────────────────────────────────────
const COMPLIANCE_OPTIONS = ['HIPAA', 'GDPR', 'SOC2', 'PCI-DSS', 'FedRAMP', 'ISO27001', 'HITRUST', 'CCPA']

const PROVIDER_COLORS = {
  aws: 'bg-orange-100 text-orange-700 border-orange-200',
  azure: 'bg-blue-100 text-blue-700 border-blue-200',
  gcp: 'bg-red-100 text-red-700 border-red-200',
  digitalocean: 'bg-cyan-100 text-cyan-700 border-cyan-200',
  oracle: 'bg-red-100 text-red-800 border-red-200',
  ibm: 'bg-blue-100 text-blue-900 border-blue-300',
  linode: 'bg-green-100 text-green-700 border-green-200',
}

const SCRIPT_LANG_LABELS = {
  hcl: 'HCL', yaml: 'YAML', bash: 'Bash', groovy: 'Groovy', json: 'JSON',
}

const CATEGORY_ICONS = {
  terraform: '🏗️', ci_cd: '🔄', kubernetes: '☸️', setup: '🖥️', docs: '📄',
}

// ──────────────────────────────────────────────────────────────────────────────
// NFR Presets
// ──────────────────────────────────────────────────────────────────────────────
const NFR_PRESETS = [
  {
    id: 'hipaa_saas',
    label: '🏥 HIPAA SaaS Startup',
    desc: 'Healthcare SaaS, strict compliance, small team',
    values: {
      availability_sla: '99.99',
      latency_p99_ms: 300,
      throughput_rps: 200,
      concurrent_users: 500,
      data_storage_gb: 100,
      compliance: ['HIPAA', 'SOC2'],
      encryption_at_rest: true,
      encryption_in_transit: true,
      data_residency_required: true,
      multi_region: false,
      disaster_recovery: true,
      monthly_budget_usd: 1500,
      team_size: 5,
      team_expertise: 'mid',
      project_type: 'web_api',
      scaling_pattern: 'horizontal',
      expected_growth: 'moderate',
      service_types: ['database', 'cache', 'secrets', 'monitoring'],
    },
  },
  {
    id: 'ecommerce',
    label: '🛒 High-Traffic E-Commerce',
    desc: 'Global storefront, high availability, auto-scaling',
    values: {
      availability_sla: '99.99',
      latency_p99_ms: 150,
      throughput_rps: 2000,
      concurrent_users: 50000,
      data_storage_gb: 500,
      compliance: ['PCI-DSS', 'GDPR'],
      encryption_at_rest: true,
      encryption_in_transit: true,
      data_residency_required: false,
      multi_region: true,
      disaster_recovery: true,
      monthly_budget_usd: 5000,
      team_size: 20,
      team_expertise: 'enterprise',
      project_type: 'web_api',
      scaling_pattern: 'auto',
      expected_growth: 'high',
      service_types: ['database', 'cache', 'queue', 'cdn', 'monitoring'],
    },
  },
  {
    id: 'ml_platform',
    label: '🤖 ML / AI Platform',
    desc: 'Data pipelines, model training, GPU workloads',
    values: {
      availability_sla: '99.9',
      latency_p99_ms: 1000,
      throughput_rps: 50,
      concurrent_users: 100,
      data_storage_gb: 5000,
      compliance: [],
      encryption_at_rest: true,
      encryption_in_transit: true,
      data_residency_required: false,
      multi_region: false,
      disaster_recovery: false,
      monthly_budget_usd: 3000,
      team_size: 8,
      team_expertise: 'mid',
      project_type: 'ml',
      scaling_pattern: 'vertical',
      expected_growth: 'moderate',
      service_types: ['database', 'storage', 'queue', 'monitoring'],
    },
  },
  {
    id: 'startup_mvp',
    label: '🚀 Lean Startup MVP',
    desc: 'Fast launch, cost-optimised, small team',
    values: {
      availability_sla: '99.9',
      latency_p99_ms: 500,
      throughput_rps: 50,
      concurrent_users: 500,
      data_storage_gb: 20,
      compliance: [],
      encryption_at_rest: true,
      encryption_in_transit: true,
      data_residency_required: false,
      multi_region: false,
      disaster_recovery: false,
      monthly_budget_usd: 200,
      team_size: 3,
      team_expertise: 'startup',
      project_type: 'web_api',
      scaling_pattern: 'serverless',
      expected_growth: 'high',
      service_types: ['database', 'cache'],
    },
  },
]

// ──────────────────────────────────────────────────────────────────────────────
// ScoreBar
// ──────────────────────────────────────────────────────────────────────────────
function ScoreBar({ value, max = 100, color = 'bg-sky-500' }) {
  const pct = Math.round((value / max) * 100)
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 bg-slate-200 rounded-full h-2">
        <div className={`${color} h-2 rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-slate-500 w-10 text-right">{value}</span>
    </div>
  )
}

// ──────────────────────────────────────────────────────────────────────────────
// ScoreBarWithTooltip
// ──────────────────────────────────────────────────────────────────────────────
const SCORE_EXPLANATIONS = {
  reliability_fit: {
    label: 'Reliability Fit',
    explain: (v) => v >= 80
      ? 'Meets or exceeds your availability SLA and disaster recovery requirements.'
      : v >= 55
      ? 'Partially meets SLA requirements — consider adding redundancy.'
      : 'May struggle to meet your stated SLA without significant configuration.',
  },
  cost_fit: {
    label: 'Cost Fit',
    explain: (v) => v >= 80
      ? 'Estimated cost fits comfortably within your monthly budget.'
      : v >= 55
      ? 'Cost is borderline — monitor usage to avoid overrun.'
      : 'Estimated cost may exceed your budget. Consider reserved instances or downsizing.',
  },
  compliance_fit: {
    label: 'Compliance Fit',
    explain: (v) => v >= 80
      ? 'Provides all required certifications and compliance controls.'
      : v >= 55
      ? 'Covers most compliance requirements — verify specific controls manually.'
      : 'Gaps exist for your required compliance standards. Review certifications carefully.',
  },
  scalability_fit: {
    label: 'Scalability Fit',
    explain: (v) => v >= 80
      ? 'Well-suited to your scaling pattern, growth trajectory, and concurrency needs.'
      : v >= 55
      ? 'Can scale to your needs with some manual configuration.'
      : 'May require significant custom work to meet your scaling demands.',
  },
}

function ScoreBarWithTooltip({ value, max = 100, color = 'bg-sky-500', dimension }) {
  const [visible, setVisible] = useState(false)
  const pct = Math.round((value / max) * 100)
  const info = SCORE_EXPLANATIONS[dimension]

  return (
    <div
      className="relative flex items-center gap-2"
      onMouseEnter={() => setVisible(true)}
      onMouseLeave={() => setVisible(false)}
    >
      <div className="flex-1 bg-slate-200 rounded-full h-2 cursor-help">
        <div className={`${color} h-2 rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-slate-500 w-10 text-right">{value}</span>

      {visible && info && (
        <div className="absolute bottom-full left-0 mb-2 z-50 w-56 bg-slate-900 text-white text-xs rounded-lg px-3 py-2 shadow-xl pointer-events-none">
          <p className="font-semibold mb-1">{info.label}: {value}/100</p>
          <p className="text-slate-300 leading-snug">{info.explain(value)}</p>
          <div className="absolute bottom-[-5px] left-4 w-2.5 h-2.5 bg-slate-900 rotate-45" />
        </div>
      )}
    </div>
  )
}

// ──────────────────────────────────────────────────────────────────────────────
// Script Viewer
// ──────────────────────────────────────────────────────────────────────────────
function ScriptViewer({ scriptResult, provider }) {
  const [activeCategory, setActiveCategory] = useState(scriptResult.scripts[0]?.category ?? 'terraform')
  const [activeFile, setActiveFile] = useState(0)
  const [copied, setCopied] = useState(false)
  const [zipping, setZipping] = useState(false)

  const byCategory = {}
  for (const s of scriptResult.scripts) {
    if (!byCategory[s.category]) byCategory[s.category] = []
    byCategory[s.category].push(s)
  }

  const filesInCategory = byCategory[activeCategory] ?? []
  const currentScript = filesInCategory[activeFile] ?? filesInCategory[0]

  function handleCopy() {
    if (!currentScript) return
    navigator.clipboard.writeText(currentScript.content).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  function handleDownload() {
    if (!currentScript) return
    const blob = new Blob([currentScript.content], { type: 'text/plain' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = currentScript.filename.split('/').pop()
    a.click()
    URL.revokeObjectURL(a.href)
  }

  async function handleDownloadZip() {
    setZipping(true)
    try {
      const response = await downloadScriptsZip({
        nfr: scriptResult._nfr,
        selected_provider: provider,
        project_name: scriptResult.project_name,
        services: scriptResult._services ?? [],
        include_monitoring: true,
        include_security: true,
        include_backup: true,
      })
      const url = URL.createObjectURL(response.data)
      const a = document.createElement('a')
      a.href = url
      a.download = `${scriptResult.project_name}_scripts.zip`
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      // silently ignore — user can fall back to per-file download
    } finally {
      setZipping(false)
    }
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4">
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div>
            <h3 className="font-semibold text-slate-800 text-lg">
              🚀 Generated DevOps Scripts
            </h3>
            <p className="text-sm text-slate-500 mt-0.5">
              Project: <strong>{scriptResult.project_name}</strong> ·
              Provider: <strong>{(PROVIDER_COLORS[provider] ? provider.toUpperCase() : provider)}</strong> ·
              IaC: <strong>{scriptResult.iac_tool}</strong> ·
              CI/CD: <strong>{scriptResult.ci_cd_tool}</strong>
            </p>
          </div>
          <span className="text-xs bg-emerald-100 text-emerald-700 px-2 py-1 rounded-full font-medium">
            {scriptResult.scripts.length} files generated
          </span>
          <button
            onClick={handleDownloadZip}
            disabled={zipping}
            className="text-sm bg-sky-600 hover:bg-sky-700 disabled:opacity-60 text-white px-4 py-1.5 rounded-lg font-medium transition-colors"
          >
            {zipping ? '⏳ Packing…' : '⬇ Download ZIP'}
          </button>
        </div>

        {/* Setup instructions */}
        <details className="mt-3">
          <summary className="text-sm text-sky-600 cursor-pointer font-medium hover:underline">
            📋 Setup Instructions
          </summary>
          <ol className="mt-2 space-y-1">
            {scriptResult.setup_instructions.map((inst, i) => (
              <li key={i} className="text-sm text-slate-600 pl-2">{inst}</li>
            ))}
          </ol>
        </details>
      </div>

      <div className="flex gap-4">
        {/* Category sidebar */}
        <div className="w-44 flex-shrink-0 space-y-1">
          {Object.entries(byCategory).map(([cat, files]) => (
            <button
              key={cat}
              onClick={() => { setActiveCategory(cat); setActiveFile(0) }}
              className={`w-full text-left px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                activeCategory === cat
                  ? 'bg-sky-600 text-white'
                  : 'bg-white text-slate-600 hover:bg-slate-100 border border-slate-200'
              }`}
            >
              {CATEGORY_ICONS[cat] ?? '📄'} {cat.replace('_', ' ').toUpperCase()}
              <span className="ml-1 text-xs opacity-70">({files.length})</span>
            </button>
          ))}
        </div>

        {/* Code area */}
        <div className="flex-1 min-w-0">
          {/* File tabs within category */}
          {filesInCategory.length > 1 && (
            <div className="flex gap-1 mb-2 flex-wrap">
              {filesInCategory.map((f, i) => (
                <button
                  key={i}
                  onClick={() => setActiveFile(i)}
                  className={`px-3 py-1 text-xs rounded border ${
                    activeFile === i
                      ? 'bg-slate-800 text-white border-slate-800'
                      : 'bg-white text-slate-600 border-slate-300 hover:border-slate-500'
                  }`}
                >
                  {f.filename.split('/').pop()}
                </button>
              ))}
            </div>
          )}

          {currentScript && (
            <div className="bg-slate-900 rounded-xl border border-slate-700 overflow-hidden">
              {/* File header */}
              <div className="flex items-center justify-between px-4 py-2.5 border-b border-slate-700 bg-slate-800">
                <div className="flex items-center gap-2">
                  <span className="text-slate-400 text-xs font-mono">{currentScript.filename}</span>
                  <span className="text-xs bg-slate-700 text-slate-300 px-1.5 py-0.5 rounded">
                    {SCRIPT_LANG_LABELS[currentScript.language] ?? currentScript.language}
                  </span>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={handleCopy}
                    className="text-xs text-slate-400 hover:text-white bg-slate-700 hover:bg-slate-600 px-2.5 py-1 rounded transition-colors"
                  >
                    {copied ? '✓ Copied' : 'Copy'}
                  </button>
                  <button
                    onClick={handleDownload}
                    className="text-xs text-slate-400 hover:text-white bg-slate-700 hover:bg-slate-600 px-2.5 py-1 rounded transition-colors"
                  >
                    ↓ Download
                  </button>
                </div>
              </div>

              {/* Code content */}
              <div className="p-4 overflow-x-auto max-h-[520px] overflow-y-auto">
                <pre className="text-slate-300 text-xs leading-relaxed font-mono whitespace-pre">
                  {currentScript.content}
                </pre>
              </div>

              {/* Description */}
              {currentScript.description && (
                <div className="px-4 py-2 border-t border-slate-700 text-xs text-slate-500">
                  ℹ️ {currentScript.description}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

// ──────────────────────────────────────────────────────────────────────────────
// NFR Results
// ──────────────────────────────────────────────────────────────────────────────
function NFRResults({ nfrResult, nfrData, onBack }) {
  const [selected, setSelected] = useState(nfrResult.recommended_provider)
  const [projectName, setProjectName] = useState('my-project')
  const [generating, setGenerating] = useState(false)
  const [scriptResult, setScriptResult] = useState(null)
  const [error, setError] = useState(null)

  async function handleGenerate() {
    setGenerating(true)
    setError(null)
    try {
      const result = await generateScripts({
        nfr: nfrData,
        selected_provider: selected,
        project_name: projectName,
        services: nfrData.service_types ?? [],
        include_monitoring: true,
        include_security: true,
        include_backup: true,
      })
      setScriptResult(result)
    } catch (err) {
      setError(err.response?.data?.detail ?? 'Failed to generate scripts. Please try again.')
    } finally {
      setGenerating(false)
    }
  }

  if (scriptResult) {
    return (
      <div className="space-y-4">
        <button
          onClick={() => setScriptResult(null)}
          className="text-sm text-sky-600 font-medium hover:underline"
        >
          ← Back to provider comparison
        </button>
        <ScriptViewer scriptResult={scriptResult} provider={selected} />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Provider Recommendations</h2>
          <p className="text-sm text-slate-500 mt-0.5">
            Scored against your requirements — select a provider to generate scripts
          </p>
        </div>
        <button onClick={onBack} className="text-sm text-sky-600 font-medium hover:underline">
          ← Edit requirements
        </button>
      </div>

      {/* AI reasoning */}
      <div className="bg-sky-50 border border-sky-200 rounded-xl p-4">
        <p className="text-sm text-sky-800 leading-relaxed">
          <span className="font-semibold">Analysis: </span>{nfrResult.reasoning}
        </p>
      </div>

      {/* Provider score table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-800 text-white">
            <tr>
              <th className="text-left px-4 py-3 font-semibold">Provider</th>
              <th className="text-center px-3 py-3 font-semibold">Score</th>
              <th className="text-left px-4 py-3 font-semibold min-w-[140px]">Reliability</th>
              <th className="text-left px-4 py-3 font-semibold min-w-[140px]">Cost Fit</th>
              <th className="text-left px-4 py-3 font-semibold min-w-[140px]">Compliance</th>
              <th className="text-left px-4 py-3 font-semibold min-w-[140px]">Scalability</th>
              <th className="text-center px-3 py-3 font-semibold">Est. $/mo</th>
              <th className="px-3 py-3" />
            </tr>
          </thead>
          <tbody>
            {nfrResult.scores.map((s, idx) => {
              const isTop = s.provider === nfrResult.recommended_provider
              const isSel = s.provider === selected
              return (
                <tr
                  key={s.provider}
                  className={`cursor-pointer transition-colors border-b border-slate-100 ${
                    isSel ? 'bg-sky-50' : idx % 2 === 0 ? 'bg-white hover:bg-slate-50' : 'bg-slate-50 hover:bg-white'
                  }`}
                  onClick={() => setSelected(s.provider)}
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <div className={`w-2 h-2 rounded-full ${isTop ? 'bg-emerald-400' : 'bg-slate-300'}`} />
                      <span className="font-medium text-slate-800">{s.label}</span>
                      {isTop && (
                        <span className="text-xs bg-emerald-100 text-emerald-700 px-1.5 py-0.5 rounded-full font-medium">
                          Best
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="px-3 py-3 text-center">
                    <span className={`inline-block font-bold text-base ${
                      s.score >= 75 ? 'text-emerald-600' : s.score >= 55 ? 'text-sky-600' : 'text-slate-500'
                    }`}>
                      {s.score}
                    </span>
                    <span className="text-xs text-slate-400">/100</span>
                  </td>
                  <td className="px-4 py-3">
                    <ScoreBarWithTooltip value={s.reliability_fit} dimension="reliability_fit" color={s.reliability_fit >= 80 ? 'bg-emerald-500' : 'bg-amber-400'} />
                  </td>
                  <td className="px-4 py-3">
                    <ScoreBarWithTooltip value={s.cost_fit} dimension="cost_fit" color="bg-sky-500" />
                  </td>
                  <td className="px-4 py-3">
                    <ScoreBarWithTooltip value={s.compliance_fit} dimension="compliance_fit" color={s.compliance_fit >= 80 ? 'bg-emerald-500' : 'bg-orange-400'} />
                  </td>
                  <td className="px-4 py-3">
                    <ScoreBarWithTooltip value={s.scalability_fit} dimension="scalability_fit" color="bg-violet-500" />
                  </td>
                  <td className="px-3 py-3 text-center font-semibold text-slate-700">
                    ${s.estimated_monthly_cost.toFixed(0)}
                  </td>
                  <td className="px-3 py-3">
                    <div className={`w-4 h-4 rounded-full border-2 mx-auto ${
                      isSel ? 'bg-sky-600 border-sky-600' : 'border-slate-300'
                    }`} />
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* Strengths / weaknesses for selected */}
      {(() => {
        const sel = nfrResult.scores.find(s => s.provider === selected)
        if (!sel) return null
        return (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-green-50 border border-green-200 rounded-xl p-4">
              <h4 className="font-semibold text-green-800 mb-2">✓ Strengths — {sel.label}</h4>
              <ul className="space-y-1">
                {sel.strengths.length > 0 ? sel.strengths.map((s, i) => (
                  <li key={i} className="text-sm text-green-700">• {s}</li>
                )) : <li className="text-sm text-green-600 italic">No specific strengths identified</li>}
              </ul>
            </div>
            <div className="bg-red-50 border border-red-200 rounded-xl p-4">
              <h4 className="font-semibold text-red-800 mb-2">⚠ Considerations — {sel.label}</h4>
              <ul className="space-y-1">
                {sel.weaknesses.length > 0 ? sel.weaknesses.map((w, i) => (
                  <li key={i} className="text-sm text-red-700">• {w}</li>
                )) : <li className="text-sm text-red-600 italic">No specific considerations</li>}
              </ul>
            </div>
          </div>
        )
      })()}

      {/* Architecture + compliance notes */}
      {(nfrResult.architecture_notes.length > 0 || nfrResult.compliance_notes.length > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {nfrResult.architecture_notes.length > 0 && (
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
              <h4 className="font-semibold text-slate-700 mb-2">🏗 Architecture Notes</h4>
              <ul className="space-y-1">
                {nfrResult.architecture_notes.map((n, i) => (
                  <li key={i} className="text-sm text-slate-600">• {n}</li>
                ))}
              </ul>
            </div>
          )}
          {nfrResult.compliance_notes.length > 0 && (
            <div className="bg-purple-50 border border-purple-200 rounded-xl p-4">
              <h4 className="font-semibold text-purple-800 mb-2">🔒 Compliance Coverage</h4>
              <ul className="space-y-1">
                {nfrResult.compliance_notes.map((n, i) => (
                  <li key={i} className="text-sm text-purple-700">• {n}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Generate scripts panel */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-5">
        <h3 className="font-semibold text-slate-800 mb-3">
          ⚙️ Generate DevOps Scripts for {nfrResult.scores.find(s => s.provider === selected)?.label ?? selected}
        </h3>
        <div className="flex flex-wrap items-end gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Project Name</label>
            <input
              type="text"
              value={projectName}
              onChange={e => setProjectName(e.target.value.replace(/\s+/g, '-').toLowerCase())}
              placeholder="my-project"
              className="border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400 w-48"
            />
          </div>
          <div>
            <p className="text-xs text-slate-500 mb-1">Will generate:</p>
            <div className="flex flex-wrap gap-1">
              {['Terraform IaC', `${nfrData.ci_cd_tool ?? 'GitHub Actions'} pipeline`, 'Kubernetes manifests', 'Setup script'].map(t => (
                <span key={t} className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded">{t}</span>
              ))}
            </div>
          </div>
          <button
            onClick={handleGenerate}
            disabled={generating || !projectName}
            className="ml-auto px-5 py-2.5 bg-sky-600 hover:bg-sky-700 disabled:bg-slate-300 text-white text-sm font-semibold rounded-xl transition-colors"
          >
            {generating ? 'Generating…' : '🚀 Generate Scripts'}
          </button>
        </div>
        {error && (
          <p className="mt-3 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">{error}</p>
        )}
      </div>
    </div>
  )
}

// ──────────────────────────────────────────────────────────────────────────────
// Wizard step components
// ──────────────────────────────────────────────────────────────────────────────

function Step1({ form, onChange }) {
  return (
    <div className="space-y-5">
      <h3 className="font-semibold text-slate-700 text-lg">Performance &amp; Scale</h3>

      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1">Availability SLA Requirement</label>
        <select
          value={form.availability_sla}
          onChange={e => onChange('availability_sla', e.target.value)}
          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400"
        >
          <option value="99">99% — Basic (7.3 h downtime/month allowed)</option>
          <option value="99.9">99.9% — Standard (43.8 min/month)</option>
          <option value="99.99">99.99% — High (4.4 min/month)</option>
          <option value="99.999">99.999% — Five Nines (26 sec/month)</option>
        </select>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Latency p99 target (ms)</label>
          <input type="number" min="10" max="5000" value={form.latency_p99_ms}
            onChange={e => onChange('latency_p99_ms', +e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400" />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Throughput (req/sec)</label>
          <input type="number" min="1" value={form.throughput_rps}
            onChange={e => onChange('throughput_rps', +e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400" />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Concurrent users</label>
          <input type="number" min="1" value={form.concurrent_users}
            onChange={e => onChange('concurrent_users', +e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400" />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Data storage (GB)</label>
          <input type="number" min="1" value={form.data_storage_gb}
            onChange={e => onChange('data_storage_gb', +e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400" />
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1">Expected growth</label>
        <select value={form.expected_growth} onChange={e => onChange('expected_growth', e.target.value)}
          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400">
          <option value="low">Low — steady state, minimal growth</option>
          <option value="moderate">Moderate — predictable gradual growth</option>
          <option value="high">High — rapid growth expected</option>
          <option value="hypergrowth">Hypergrowth — viral / unpredictable spikes</option>
        </select>
      </div>

      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1">Scaling pattern</label>
        <select value={form.scaling_pattern} onChange={e => onChange('scaling_pattern', e.target.value)}
          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400">
          <option value="horizontal">Horizontal — add more instances</option>
          <option value="vertical">Vertical — larger instances</option>
          <option value="serverless">Serverless — auto-scale to zero</option>
          <option value="hybrid">Hybrid — mix of approaches</option>
        </select>
      </div>
    </div>
  )
}

function Step2({ form, onChange }) {
  function toggleCompliance(cert) {
    const cur = form.compliance ?? []
    onChange('compliance', cur.includes(cert) ? cur.filter(c => c !== cert) : [...cur, cert])
  }

  return (
    <div className="space-y-5">
      <h3 className="font-semibold text-slate-700 text-lg">Compliance &amp; Geography</h3>

      <div>
        <label className="block text-sm font-medium text-slate-700 mb-2">
          Compliance requirements <span className="text-slate-400 font-normal">(select all that apply)</span>
        </label>
        <div className="flex flex-wrap gap-2">
          {COMPLIANCE_OPTIONS.map(cert => {
            const active = (form.compliance ?? []).includes(cert)
            return (
              <button
                key={cert}
                type="button"
                onClick={() => toggleCompliance(cert)}
                className={`px-3 py-1.5 rounded-lg border text-sm font-medium transition-colors ${
                  active
                    ? 'bg-purple-600 text-white border-purple-600'
                    : 'bg-white text-slate-600 border-slate-300 hover:border-purple-400'
                }`}
              >
                {cert}
              </button>
            )
          })}
        </div>
        {form.compliance?.length === 0 && (
          <p className="text-xs text-slate-400 mt-1">None selected — compliance will not factor into scoring</p>
        )}
      </div>

      <div className="grid grid-cols-2 gap-4">
        <label className="flex items-center gap-3 cursor-pointer bg-white border border-slate-200 rounded-xl p-4 hover:border-sky-400">
          <input type="checkbox" checked={form.multi_region}
            onChange={e => onChange('multi_region', e.target.checked)}
            className="w-4 h-4 text-sky-600" />
          <div>
            <p className="text-sm font-medium text-slate-700">Multi-region deployment</p>
            <p className="text-xs text-slate-400">Active-active or active-passive across regions</p>
          </div>
        </label>
        <label className="flex items-center gap-3 cursor-pointer bg-white border border-slate-200 rounded-xl p-4 hover:border-sky-400">
          <input type="checkbox" checked={form.disaster_recovery}
            onChange={e => onChange('disaster_recovery', e.target.checked)}
            className="w-4 h-4 text-sky-600" />
          <div>
            <p className="text-sm font-medium text-slate-700">Disaster recovery</p>
            <p className="text-xs text-slate-400">Cross-region backups + automated failover</p>
          </div>
        </label>
        <label className="flex items-center gap-3 cursor-pointer bg-white border border-slate-200 rounded-xl p-4 hover:border-sky-400">
          <input type="checkbox" checked={form.data_residency_required}
            onChange={e => onChange('data_residency_required', e.target.checked)}
            className="w-4 h-4 text-sky-600" />
          <div>
            <p className="text-sm font-medium text-slate-700">Data residency required</p>
            <p className="text-xs text-slate-400">Data must stay within specific regions</p>
          </div>
        </label>
        <label className="flex items-center gap-3 cursor-pointer bg-white border border-slate-200 rounded-xl p-4 hover:border-sky-400">
          <input type="checkbox" checked={form.encryption_at_rest}
            onChange={e => onChange('encryption_at_rest', e.target.checked)}
            className="w-4 h-4 text-sky-600" />
          <div>
            <p className="text-sm font-medium text-slate-700">Encryption at rest</p>
            <p className="text-xs text-slate-400">All storage and databases encrypted</p>
          </div>
        </label>
      </div>
    </div>
  )
}

function Step3({ form, onChange }) {
  return (
    <div className="space-y-5">
      <h3 className="font-semibold text-slate-700 text-lg">Budget &amp; Team</h3>

      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1">
          Monthly budget (USD) — <span className="text-slate-500">${form.monthly_budget_usd}/mo</span>
        </label>
        <input type="range" min="50" max="10000" step="50" value={form.monthly_budget_usd}
          onChange={e => onChange('monthly_budget_usd', +e.target.value)}
          className="w-full" />
        <div className="flex justify-between text-xs text-slate-400 mt-0.5">
          <span>$50</span><span>$2,500</span><span>$10,000</span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Team size</label>
          <input type="number" min="1" max="1000" value={form.team_size}
            onChange={e => onChange('team_size', +e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400" />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Team expertise</label>
          <select value={form.team_expertise} onChange={e => onChange('team_expertise', e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400">
            <option value="startup">Startup — small, generalist team</option>
            <option value="mid">Mid-level — experienced engineers</option>
            <option value="enterprise">Enterprise — dedicated ops / SRE team</option>
          </select>
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1">Project type</label>
        <select value={form.project_type} onChange={e => onChange('project_type', e.target.value)}
          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400">
          <option value="web_api">Web API / REST service</option>
          <option value="microservices">Microservices architecture</option>
          <option value="data_pipeline">Data pipeline / ETL</option>
          <option value="ml">ML / AI workloads</option>
          <option value="iot">IoT / event-driven</option>
          <option value="mobile_backend">Mobile backend</option>
        </select>
      </div>

      <div>
        <label className="block text-sm font-medium text-slate-700 mb-2">
          Service types to provision <span className="text-slate-400 font-normal">(select all needed)</span>
        </label>
        <div className="flex flex-wrap gap-2">
          {['database', 'cache', 'queue', 'storage', 'container', 'serverless', 'cdn', 'secrets', 'monitoring', 'search', 'email', 'ml'].map(svc => {
            const active = (form.service_types ?? []).includes(svc)
            return (
              <button key={svc} type="button"
                onClick={() => {
                  const cur = form.service_types ?? []
                  onChange('service_types', active ? cur.filter(s => s !== svc) : [...cur, svc])
                }}
                className={`px-3 py-1.5 rounded-lg border text-sm transition-colors ${
                  active ? 'bg-sky-600 text-white border-sky-600' : 'bg-white text-slate-600 border-slate-300 hover:border-sky-400'
                }`}
              >
                {svc}
              </button>
            )
          })}
        </div>
      </div>
    </div>
  )
}

function Step4({ form, onChange }) {
  function RadioGroup({ label, field, options }) {
    return (
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-2">{label}</label>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          {options.map(({ value, label: optLabel, hint }) => (
            <label key={value}
              className={`flex flex-col gap-0.5 cursor-pointer border rounded-xl p-3 transition-colors ${
                form[field] === value ? 'border-sky-500 bg-sky-50' : 'border-slate-200 hover:border-slate-300'
              }`}
            >
              <input type="radio" name={field} value={value} checked={form[field] === value}
                onChange={() => onChange(field, value)} className="sr-only" />
              <span className="text-sm font-medium text-slate-800">{optLabel}</span>
              {hint && <span className="text-xs text-slate-400">{hint}</span>}
            </label>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <h3 className="font-semibold text-slate-700 text-lg">DevOps Preferences</h3>

      <RadioGroup label="CI/CD Tool" field="ci_cd_tool" options={[
        { value: 'github_actions', label: 'GitHub Actions', hint: 'YAML workflows' },
        { value: 'gitlab_ci',      label: 'GitLab CI',      hint: '.gitlab-ci.yml' },
        { value: 'jenkins',        label: 'Jenkins',        hint: 'Declarative pipeline' },
        { value: 'azure_devops',   label: 'Azure DevOps',   hint: 'azure-pipelines.yml' },
        { value: 'circleci',       label: 'CircleCI',       hint: '.circleci/config.yml' },
      ]} />

      <RadioGroup label="Container Strategy" field="container_strategy" options={[
        { value: 'kubernetes',    label: 'Kubernetes',     hint: 'Managed K8s cluster' },
        { value: 'docker_compose',label: 'Docker Compose', hint: 'Single host / dev' },
        { value: 'serverless',    label: 'Serverless',     hint: 'FaaS / containers-on-demand' },
        { value: 'ecs',           label: 'ECS Fargate',    hint: 'AWS managed containers' },
      ]} />

      <RadioGroup label="Infrastructure as Code" field="iac_tool" options={[
        { value: 'terraform',      label: 'Terraform',       hint: 'HCL — most widely used' },
        { value: 'pulumi',         label: 'Pulumi',          hint: 'TypeScript / Python' },
        { value: 'bicep',          label: 'Bicep',           hint: 'Azure native' },
        { value: 'cloudformation', label: 'CloudFormation',  hint: 'AWS native' },
        { value: 'cdk',            label: 'CDK',             hint: 'AWS CDK (code-first)' },
      ]} />

      <RadioGroup label="Project Management" field="project_management" options={[
        { value: 'github_projects', label: 'GitHub Projects', hint: 'Kanban + issues' },
        { value: 'jira',            label: 'Jira',            hint: 'Enterprise tracking' },
        { value: 'linear',          label: 'Linear',          hint: 'Modern + fast' },
        { value: 'azure_boards',    label: 'Azure Boards',    hint: 'Azure DevOps' },
        { value: 'notion',          label: 'Notion',          hint: 'Docs + tasks' },
      ]} />

      <div>
        <label className="block text-sm font-medium text-slate-700 mb-2">Git Workflow</label>
        <select value={form.git_workflow} onChange={e => onChange('git_workflow', e.target.value)}
          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400">
          <option value="github_flow">GitHub Flow — main + feature branches</option>
          <option value="gitflow">Git Flow — develop + release + hotfix branches</option>
          <option value="trunk_based">Trunk-based development — short-lived branches</option>
        </select>
      </div>
    </div>
  )
}

// ──────────────────────────────────────────────────────────────────────────────
// Main NFR Advisor Page
// ──────────────────────────────────────────────────────────────────────────────
const DEFAULT_FORM = {
  availability_sla: '99.9',
  latency_p99_ms: 200,
  throughput_rps: 100,
  concurrent_users: 1000,
  data_storage_gb: 50,
  data_growth_monthly_pct: 10.0,
  compliance: [],
  data_residency_required: false,
  encryption_at_rest: true,
  encryption_in_transit: true,
  regions: ['us-east'],
  multi_region: false,
  disaster_recovery: false,
  monthly_budget_usd: 500,
  team_size: 5,
  team_expertise: 'mid',
  project_type: 'web_api',
  scaling_pattern: 'horizontal',
  expected_growth: 'moderate',
  ci_cd_tool: 'github_actions',
  git_workflow: 'github_flow',
  container_strategy: 'kubernetes',
  iac_tool: 'terraform',
  project_management: 'github_projects',
  issue_tracking: true,
  sprint_planning: true,
  code_review_workflow: true,
  service_types: [],
  preferred_providers: [],
}

const STEPS = [
  { id: 1, label: 'Performance' },
  { id: 2, label: 'Compliance' },
  { id: 3, label: 'Budget & Team' },
  { id: 4, label: 'DevOps' },
]

export default function NFRAdvisorPage() {
  const [step, setStep] = useState(1)
  const [form, setForm] = useState(DEFAULT_FORM)
  const [loading, setLoading] = useState(false)
  const [nfrResult, setNfrResult] = useState(null)
  const [error, setError] = useState(null)
  const [appliedPreset, setAppliedPreset] = useState(null)

  function onChange(field, value) {
    setForm(f => ({ ...f, [field]: value }))
  }

  function applyPreset(preset) {
    setForm(f => ({ ...f, ...preset.values }))
    setAppliedPreset(preset.id)
  }

  async function handleAnalyze() {
    setLoading(true)
    setError(null)
    try {
      const result = await analyzeNFR(form)
      setNfrResult(result)
    } catch (err) {
      setError(err.response?.data?.detail ?? 'Analysis failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  if (nfrResult) {
    return (
      <NFRResults
        nfrResult={nfrResult}
        nfrData={form}
        onBack={() => setNfrResult(null)}
      />
    )
  }

  return (
    <div className="max-w-3xl mx-auto">
      <div className="text-center mb-8">
        <h2 className="text-2xl font-bold text-slate-800">NFR Advisor &amp; DevOps Generator</h2>
        <p className="mt-2 text-slate-500">
          Define your non-functional requirements and get ranked cloud provider recommendations
          with auto-generated Terraform, CI/CD pipelines, and Kubernetes manifests.
        </p>
      </div>

      {/* Presets */}
      <div className="mb-8">
        <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-3">Quick-start with a preset</p>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {NFR_PRESETS.map(preset => (
            <button
              key={preset.id}
              onClick={() => applyPreset(preset)}
              className={`text-left rounded-xl border px-3 py-2.5 transition-colors ${
                appliedPreset === preset.id
                  ? 'border-sky-500 bg-sky-50 ring-2 ring-sky-300'
                  : 'border-slate-200 hover:border-sky-300 hover:bg-sky-50 bg-white'
              }`}
            >
              <p className="text-sm font-semibold text-slate-800 leading-snug">{preset.label}</p>
              <p className="text-xs text-slate-400 mt-0.5 leading-snug">{preset.desc}</p>
            </button>
          ))}
        </div>
        {appliedPreset && (
          <p className="text-xs text-sky-600 mt-2">
            ✔ Preset applied — review and adjust the form below as needed.
          </p>
        )}
      </div>

      {/* Step progress */}
      <div className="flex items-center mb-8">
        {STEPS.map((s, i) => (
          <div key={s.id} className="flex items-center flex-1">
            <div className="flex flex-col items-center">
              <button
                onClick={() => step > s.id && setStep(s.id)}
                disabled={step < s.id}
                className={`w-9 h-9 rounded-full border-2 flex items-center justify-center text-sm font-semibold transition-colors ${
                  step > s.id
                    ? 'bg-sky-600 border-sky-600 text-white cursor-pointer'
                    : step === s.id
                    ? 'border-sky-600 text-sky-600'
                    : 'border-slate-300 text-slate-400'
                }`}
              >
                {step > s.id ? '✓' : s.id}
              </button>
              <span className={`text-xs mt-1 ${step === s.id ? 'text-sky-600 font-medium' : 'text-slate-400'}`}>
                {s.label}
              </span>
            </div>
            {i < STEPS.length - 1 && (
              <div className={`flex-1 h-0.5 mx-1 mb-4 ${step > s.id ? 'bg-sky-600' : 'bg-slate-200'}`} />
            )}
          </div>
        ))}
      </div>

      {/* Step content */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 mb-6">
        {step === 1 && <Step1 form={form} onChange={onChange} />}
        {step === 2 && <Step2 form={form} onChange={onChange} />}
        {step === 3 && <Step3 form={form} onChange={onChange} />}
        {step === 4 && <Step4 form={form} onChange={onChange} />}
      </div>

      {error && (
        <div className="mb-4 bg-red-50 border border-red-200 rounded-xl px-4 py-3 text-sm text-red-700">
          <span className="font-semibold">Error: </span>{error}
        </div>
      )}

      {/* Navigation */}
      <div className="flex justify-between items-center">
        <button
          onClick={() => setStep(s => Math.max(1, s - 1))}
          disabled={step === 1}
          className="px-4 py-2 text-sm text-slate-600 border border-slate-300 rounded-lg hover:bg-slate-50 disabled:opacity-40 transition-colors"
        >
          ← Back
        </button>

        <span className="text-xs text-slate-400">Step {step} of {STEPS.length}</span>

        {step < STEPS.length ? (
          <button
            onClick={() => setStep(s => s + 1)}
            className="px-5 py-2 bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold rounded-xl transition-colors"
          >
            Next →
          </button>
        ) : (
          <button
            onClick={handleAnalyze}
            disabled={loading}
            className="px-6 py-2.5 bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-300 text-white text-sm font-semibold rounded-xl transition-colors"
          >
            {loading ? 'Analysing…' : '🔍 Analyse Requirements'}
          </button>
        )}
      </div>
    </div>
  )
}
