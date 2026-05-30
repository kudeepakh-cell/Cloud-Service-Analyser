import { useState } from 'react'
import { lintIaC } from '../api'

const SEV_COLORS = {
  critical: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-400',
  high: 'bg-orange-100 text-orange-700 dark:bg-orange-900/40 dark:text-orange-400',
  medium: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/40 dark:text-yellow-300',
  low: 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-400',
}

const EXAMPLE_TF = `terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

resource "aws_instance" "web" {
  ami           = "ami-0abcdef1234567890"
  instance_type = "t3.micro"
  associate_public_ip_address = true

  tags = {
    Name        = "web-server"
    Environment = "production"
  }
}

resource "aws_security_group" "web_sg" {
  name = "web-sg"

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
`

export default function IaCLinterPage() {
  const [iacText, setIacText] = useState(EXAMPLE_TF)
  const [iacType, setIacType] = useState('terraform')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await lintIaC({ iac_text: iacText, iac_type: iacType })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Linting failed')
    } finally {
      setLoading(false)
    }
  }

  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'
  const input = 'w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500'
  const scoreColor = result ? (result.score >= 80 ? 'text-green-500' : result.score >= 50 ? 'text-yellow-500' : 'text-red-500') : ''

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">IaC Linter</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Static analysis for Terraform and other IaC files — detect security issues, hardcoded secrets, and policy violations.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div className="flex gap-2">
          {['terraform', 'cloudformation', 'bicep'].map(t => (
            <button key={t} type="button" onClick={() => setIacType(t)}
              className={`px-3 py-1 rounded-lg text-sm font-medium border transition-colors ${iacType === t ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white dark:bg-slate-700 text-slate-600 dark:text-slate-300 border-slate-300 dark:border-slate-600'}`}>
              {t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          ))}
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">IaC Code *</label>
          <textarea required rows={12} className={`${input} font-mono text-xs`} value={iacText} onChange={e => setIacText(e.target.value)} />
        </div>
        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Linting…' : 'Run IaC Lint'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          <div className={`${card} flex items-center gap-6`}>
            <div className="text-center">
              <div className={`text-5xl font-bold ${scoreColor}`}>{result.score}</div>
              <div className="text-xs text-slate-500 mt-1">IaC Score /100</div>
            </div>
            <div className="flex-1 flex flex-wrap gap-2">
              {Object.entries(result.summary || {}).map(([sev, count]) => count > 0 && (
                <span key={sev} className={`px-2 py-0.5 rounded text-xs font-semibold ${SEV_COLORS[sev]}`}>{count} {sev}</span>
              ))}
            </div>
          </div>

          {result.recommendations?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Recommendations</h3>
              <ul className="space-y-2">
                {result.recommendations.map((r, i) => (
                  <li key={i} className="flex gap-2 text-sm text-slate-700 dark:text-slate-300">
                    <span className="text-indigo-500 mt-0.5">→</span><span>{r}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {result.issues?.length > 0 && (
            <div className={card}>
              <h3 className="font-semibold text-slate-900 dark:text-white mb-3">Issues ({result.issues.length})</h3>
              <div className="space-y-2">
                {result.issues.map((iss, i) => (
                  <div key={i} className="border border-slate-200 dark:border-slate-700 rounded-lg p-3">
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`px-2 py-0.5 rounded text-xs font-semibold ${SEV_COLORS[iss.severity]}`}>{iss.severity.toUpperCase()}</span>
                      <span className="text-xs font-mono text-slate-400">{iss.rule_id}</span>
                      <span className="text-sm font-medium text-slate-700 dark:text-slate-300 truncate">{iss.resource}</span>
                      {iss.line && <span className="text-xs text-slate-400 ml-auto">line {iss.line}</span>}
                    </div>
                    <p className="text-sm text-slate-700 dark:text-slate-300">{iss.issue}</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Fix: {iss.fix}</p>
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
