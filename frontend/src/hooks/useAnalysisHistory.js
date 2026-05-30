import { useState, useCallback } from 'react'

const STORAGE_KEY = 'csa_analysis_history'
const MAX_ENTRIES = 10

function load() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
  } catch {
    return []
  }
}

export function useAnalysisHistory() {
  const [history, setHistory] = useState(load)

  const addEntry = useCallback((result) => {
    setHistory(prev => {
      const entry = {
        id: Date.now(),
        savedAt: new Date().toISOString(),
        filename: result.filename,
        total_services: result.total_services,
        result,
      }
      const next = [entry, ...prev].slice(0, MAX_ENTRIES)
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
      return next
    })
  }, [])

  const removeEntry = useCallback((id) => {
    setHistory(prev => {
      const next = prev.filter(e => e.id !== id)
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
      return next
    })
  }, [])

  const clearHistory = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY)
    setHistory([])
  }, [])

  return { history, addEntry, removeEntry, clearHistory }
}
