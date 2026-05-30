import { useState } from 'react'
import { generateADR } from '../api'

const EXAMPLE_OPTIONS = [
  { title: 'PostgreSQL', pros: 'ACID, mature, rich ecosystem', cons: 'Complex HA setup, vertical scaling limits' },
  { title: 'MongoDB', pros: 'Flexible schema, horizontal scaling', cons: 'No joins, eventual consistency' },
  { title: 'DynamoDB', pros: 'Fully managed, infinite scale', cons: 'AWS lock-in, complex query model' },
]

export default function ADRPage() {
  const [form, setForm] = useState({
    title: '',
    context: '',
    options: EXAMPLE_OPTIONS,
    constraints: '',
    deciders: '',
  })
  const [optionText, setOptionText] = useState(JSON.stringify(EXAMPLE_OPTIONS, null, 2))
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      let parsedOptions = EXAMPLE_OPTIONS
      try { parsedOptions = JSON.parse(optionText) } catch {}
      const constraints = form.constraints.split(',').map(s => s.trim()).filter(Boolean)
      const deciders = form.deciders.split(',').map(s => s.trim()).filter(Boolean)
      const res = await generateADR({ ...form, options: parsedOptions, constraints, deciders })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to generate ADR')
    } finally {
      setLoading(false)
    }
  }

  const input = 'w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500'
  const label = 'block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1'
  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">ADR Generator</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Generate a structured Architecture Decision Record from your options and constraints.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className={label}>Decision Title *</label>
          <input required className={input} placeholder="Choose primary database for user service" value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))} />
        </div>
        <div>
          <label className={label}>Context & Problem Statement *</label>
          <textarea required rows={3} className={input} placeholder="Describe the architectural challenge and why a decision is needed..." value={form.context} onChange={e => setForm(f => ({ ...f, context: e.target.value }))} />
        </div>
        <div>
          <label className={label}>Options (JSON array) *</label>
          <textarea rows={8} className={`${input} font-mono text-xs`} value={optionText} onChange={e => setOptionText(e.target.value)} />
          <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">Each option: {'{ "title": "...", "pros": "...", "cons": "..." }'}</p>
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className={label}>Constraints (comma-separated)</label>
            <input className={input} placeholder="budget, team expertise, open-source" value={form.constraints} onChange={e => setForm(f => ({ ...f, constraints: e.target.value }))} />
          </div>
          <div>
            <label className={label}>Deciders (comma-separated)</label>
            <input className={input} placeholder="Alice (CTO), Bob (Lead Engineer)" value={form.deciders} onChange={e => setForm(f => ({ ...f, deciders: e.target.value }))} />
          </div>
        </div>
        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Generating ADR…' : 'Generate ADR'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          <div className={card}>
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-slate-900 dark:text-white">{result.title}</h3>
              <span className="px-3 py-1 rounded-full text-sm font-medium bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-400">
                Decision: {result.decision}
              </span>
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-400">{result.rationale}</p>
          </div>

          <div className={card}>
            <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Option Scores</h3>
            <div className="space-y-2">
              {result.options_scored?.map((o, i) => (
                <div key={i} className="flex items-center gap-3">
                  <span className="w-40 text-sm text-slate-700 dark:text-slate-300 truncate">{o.title}</span>
                  <div className="flex-1 bg-slate-100 dark:bg-slate-700 rounded-full h-2">
                    <div className="bg-indigo-500 h-2 rounded-full" style={{ width: `${(o.score / 10) * 100}%` }} />
                  </div>
                  <span className="text-sm font-medium text-slate-700 dark:text-slate-300 w-10 text-right">{o.score}/10</span>
                  {o.is_chosen && <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full">Chosen</span>}
                </div>
              ))}
            </div>
          </div>

          <div className={card}>
            <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Full ADR Document</h3>
            <pre className="text-xs bg-slate-50 dark:bg-slate-900 rounded-lg p-4 overflow-auto whitespace-pre-wrap text-slate-700 dark:text-slate-300 max-h-96">
              {result.adr_markdown}
            </pre>
            <button onClick={() => navigator.clipboard.writeText(result.adr_markdown)} className="mt-3 text-sm text-indigo-600 dark:text-indigo-400 hover:underline">
              Copy Markdown
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
