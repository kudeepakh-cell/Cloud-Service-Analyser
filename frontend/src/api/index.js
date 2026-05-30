import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export async function analyzeCompose(file) {
  const form = new FormData()
  form.append('file', file)
  const { data } = await api.post('/analyze', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function analyzeNFR(nfrData) {
  const { data } = await api.post('/nfr/analyze', nfrData)
  return data
}

export async function generateScripts(req) {
  const { data } = await api.post('/scripts/generate', req)
  return data
}

export async function downloadScriptsZip(req) {
  const response = await api.post('/scripts/zip', req, { responseType: 'blob' })
  return response
}

// ── New Tools ─────────────────────────────────────────────────────────────────

export async function generateADR(inp) {
  const { data } = await api.post('/adr/generate', inp)
  return data
}

export async function estimateCosts(inp) {
  const { data } = await api.post('/cost/estimate', inp)
  return data
}

export async function assessMigration(inp) {
  const { data } = await api.post('/migration/assess', inp)
  return data
}

export async function checkSecurity(inp) {
  const { data } = await api.post('/security/check', inp)
  return data
}

export async function validateAPI(inp) {
  const { data } = await api.post('/api/validate', inp)
  return data
}

export async function lintIaC(inp) {
  const { data } = await api.post('/iac/lint', inp)
  return data
}

export async function recommendObservability(inp) {
  const { data } = await api.post('/observability/recommend', inp)
  return data
}

export async function mapTeamTopology(inp) {
  const { data } = await api.post('/team/topology', inp)
  return data
}

export async function planDR(inp) {
  const { data } = await api.post('/dr/plan', inp)
  return data
}

export async function scanVulnerabilities(inp) {
  const { data } = await api.post('/vuln/scan', inp)
  return data
}

export async function generateRunbook(inp) {
  const { data } = await api.post('/runbook/generate', inp)
  return data
}

export async function scorePortability(inp) {
  const { data } = await api.post('/portability/score', inp)
  return data
}
