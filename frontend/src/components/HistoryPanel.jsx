export default function HistoryPanel({ history, onRestore, onRemove, onClear }) {
  return (
    <div className="mt-8">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-300">
          📂 Recent Analyses
        </h3>
        {history.length > 0 && (
          <button
            onClick={onClear}
            className="text-xs text-red-500 hover:underline"
          >
            Clear all
          </button>
        )}
      </div>

      {history.length === 0 && (
        <p className="text-xs text-slate-400 dark:text-slate-500 text-center py-4 border border-dashed border-slate-200 dark:border-slate-700 rounded-xl">
          No analyses saved yet. Upload a compose file and results will appear here.
        </p>
      )}

      <div className="space-y-2">
        {history.map(entry => (
          <div
            key={entry.id}
            className="flex items-center justify-between bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-4 py-3 shadow-sm"
          >
            <div className="min-w-0">
              <p className="text-sm font-medium text-slate-800 dark:text-slate-200 truncate">
                {entry.filename}
              </p>
              <p className="text-xs text-slate-400 mt-0.5">
                {entry.total_services} service{entry.total_services !== 1 ? 's' : ''} ·{' '}
                {new Date(entry.savedAt).toLocaleString()}
              </p>
            </div>
            <div className="flex gap-2 ml-4 flex-shrink-0">
              <button
                onClick={() => onRestore(entry.result)}
                className="text-xs bg-sky-50 hover:bg-sky-100 text-sky-700 border border-sky-200 rounded-lg px-3 py-1 font-medium transition-colors"
              >
                Restore
              </button>
              <button
                onClick={() => onRemove(entry.id)}
                className="text-xs text-slate-400 hover:text-red-500 transition-colors"
                title="Remove"
              >
                ✕
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
