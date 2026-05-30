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
