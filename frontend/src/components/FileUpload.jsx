import { useRef, useState } from 'react'

export default function FileUpload({ onUpload, loading }) {
  const inputRef = useRef(null)
  const [dragOver, setDragOver] = useState(false)
  const [fileName, setFileName] = useState(null)
  const [error, setError] = useState(null)

  function validate(file) {
    if (!file) return 'No file selected.'
    if (!file.name.match(/\.(yml|yaml)$/i)) return 'Only .yml / .yaml files are accepted.'
    if (file.size > 1_000_000) return 'File is too large (max 1 MB).'
    return null
  }

  function handleFile(file) {
    const err = validate(file)
    if (err) { setError(err); return }
    setError(null)
    setFileName(file.name)
    onUpload(file)
  }

  function onDrop(e) {
    e.preventDefault()
    setDragOver(false)
    const file = e.dataTransfer.files[0]
    handleFile(file)
  }

  function onInputChange(e) {
    handleFile(e.target.files[0])
    e.target.value = ''
  }

  return (
    <div
      onClick={() => !loading && inputRef.current.click()}
      onDragOver={e => { e.preventDefault(); setDragOver(true) }}
      onDragLeave={() => setDragOver(false)}
      onDrop={onDrop}
      className={`
        relative border-2 border-dashed rounded-2xl px-8 py-14 text-center cursor-pointer
        transition-all duration-200 select-none
        ${dragOver
          ? 'border-sky-400 bg-sky-50 dark:bg-sky-900/20'
          : 'border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 hover:border-sky-400 hover:bg-sky-50 dark:hover:bg-sky-900/20'}
        ${loading ? 'opacity-60 cursor-not-allowed' : ''}
      `}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".yml,.yaml"
        className="hidden"
        onChange={onInputChange}
        disabled={loading}
      />

      {loading ? (
        <div className="flex flex-col items-center gap-3">
          <svg className="animate-spin w-10 h-10 text-sky-500" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          <p className="text-slate-500 dark:text-slate-400 font-medium">Analysing services…</p>
        </div>
      ) : (
        <div className="flex flex-col items-center gap-3">
          <svg className="w-12 h-12 text-slate-400 dark:text-slate-500" fill="none" viewBox="0 0 24 24" strokeWidth={1.2} stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round"
              d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
          </svg>
          <p className="text-slate-600 dark:text-slate-300 font-semibold text-lg">
            {fileName ? `Re-upload or drop another file` : 'Drag & drop your docker-compose.yml'}
          </p>
          <p className="text-slate-400 dark:text-slate-500 text-sm">or <span className="text-sky-600 dark:text-sky-400 font-medium underline">click to browse</span></p>
          {fileName && (
            <span className="mt-1 text-xs bg-sky-100 text-sky-700 px-3 py-1 rounded-full font-medium">{fileName}</span>
          )}
        </div>
      )}

      {error && (
        <p className="mt-4 text-sm text-red-600 font-medium">{error}</p>
      )}
    </div>
  )
}
