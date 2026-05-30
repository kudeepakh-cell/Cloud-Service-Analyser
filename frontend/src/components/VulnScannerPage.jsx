import { useState } from 'react'
import { scanVulnerabilities } from '../api'

const SEV_COLORS = {
  critical: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-400',
  high: 'bg-orange-100 text-orange-700 dark:bg-orange-900/40 dark:text-orange-400',
  medium: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/40 dark:text-yellow-300',
  low: 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-400',
}

const SEV_ORDER = ['critical', 'high', 'medium', 'low']

export default function VulnScannerPage() {
  const [imagesText, setImagesText] = useState('postgres:13, redis:6, nginx:1.21, mongo:4.4')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const images = imagesText.split(',').map(s => s.trim()).filter(Boolean)
      const res = await scanVulnerabilities({ images })
      setResult(res)
    } catch (err) {
      setError(err.response?.data?.detail || 'Scan failed')
    } finally {
      setLoading(false)
    }
  }

  const card = 'bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-6'

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-4">
      <div className={card}>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-white mb-1">Vulnerability Scanner</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">Scan container images for known CVEs using a curated vulnerability database.</p>
      </div>

      <form onSubmit={handleSubmit} className={`${card} space-y-4`}>
        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Container Images (comma-separated) *</label>
          <textarea required rows={3} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            placeholder="postgres:13, redis:6.2, nginx:1.21, node:16-alpine..." value={imagesText} onChange={e => setImagesText(e.target.value)} />
          <p className="text-xs text-slate-400 mt-1">Include tags for more precise results (e.g., postgres:13 instead of postgres:latest)</p>
        </div>
        <button type="submit" disabled={loading} className="w-full py-2 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
          {loading ? 'Scanning…' : 'Scan Images'}
        </button>
        {error && <p className="text-red-500 text-sm">{error}</p>}
      </form>

      {result && (
        <div className="space-y-4">
          <div className={`${card} flex flex-wrap gap-4`}>
            {SEV_ORDER.map(sev => (
              <div key={sev} className="flex items-center gap-2">
                <span className={`text-2xl font-bold ${sev === 'critical' ? 'text-red-600' : sev === 'high' ? 'text-orange-600' : sev === 'medium' ? 'text-yellow-600' : 'text-blue-600'}`}>
                  {result.summary?.[sev] ?? 0}
                </span>
                <span className="text-sm text-slate-500 capitalize">{sev}</span>
              </div>
            ))}
            <div className="ml-auto text-sm text-slate-500">
              {result.vulnerabilities?.length ?? 0} total CVEs across {result.images_scanned ?? 0} images
            </div>
          </div>

          {result.vulnerabilities?.length > 0 ? (
            Object.entries(
              result.vulnerabilities.reduce((acc, v) => {
                ;(acc[v.image] = acc[v.image] || []).push(v)
                return acc
              }, {})
            ).map(([image, vulns]) => (
              <div key={image} className={card}>
                <h3 className="font-semibold text-slate-900 dark:text-white mb-3 font-mono text-sm">{image}</h3>
                <div className="space-y-2">
                  {vulns.sort((a, b) => SEV_ORDER.indexOf(a.severity) - SEV_ORDER.indexOf(b.severity)).map((v, i) => (
                    <div key={i} className="flex items-start gap-3 border border-slate-200 dark:border-slate-700 rounded-lg p-3">
                      <span className={`text-xs px-2 py-0.5 rounded font-semibold whitespace-nowrap mt-0.5 ${SEV_COLORS[v.severity]}`}>{v.severity.toUpperCase()}</span>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-xs font-mono font-medium text-slate-700 dark:text-slate-300">{v.cve_id}</span>
                          {v.cvss_score > 0 && <span className="text-xs text-slate-400">CVSS {v.cvss_score}</span>}
                          {v.fix_version && <span className="text-xs bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-400 px-2 py-0.5 rounded">Fix: {v.fix_version}</span>}
                        </div>
                        <p className="text-sm text-slate-600 dark:text-slate-400">{v.description}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))
          ) : (
            <div className={`${card} text-center py-8`}>
              <p className="text-green-600 dark:text-green-400 font-medium">No known CVEs found in scanned images.</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
