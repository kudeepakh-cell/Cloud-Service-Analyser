export default function Header({ darkMode, onToggleDark }) {
  return (
    <header className="bg-gradient-to-r from-slate-800 to-slate-900 text-white shadow-lg">
      <div className="max-w-7xl mx-auto px-6 py-5 flex items-center gap-4">
        <div className="flex items-center gap-3">
          {/* Cloud icon */}
          <svg className="w-9 h-9 text-sky-400" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round"
              d="M2.25 15a4.5 4.5 0 004.5 4.5H18a3.75 3.75 0 001.332-7.257 3 3 0 00-3.758-3.848 5.25 5.25 0 00-10.233 2.33A4.502 4.502 0 002.25 15z" />
          </svg>
          <div>
            <h1 className="text-xl font-bold leading-none">Cloud Service Analyser</h1>
            <p className="text-slate-400 text-xs mt-0.5">
              Upload a <code className="bg-slate-700 px-1 rounded">docker-compose.yml</code> and compare AWS · Azure · GCP · DigitalOcean · Oracle · IBM · Linode
            </p>
          </div>
        </div>
        <div className="ml-auto flex items-center gap-3 flex-wrap justify-end">
          <div className="flex gap-2 text-xs font-medium flex-wrap justify-end">
            {[
              { label: 'AWS',          color: 'bg-amber-500' },
              { label: 'Azure',        color: 'bg-blue-500' },
              { label: 'GCP',          color: 'bg-green-500' },
              { label: 'DigitalOcean', color: 'bg-sky-500' },
              { label: 'Oracle',       color: 'bg-red-600' },
              { label: 'IBM',          color: 'bg-indigo-600' },
              { label: 'Linode',       color: 'bg-emerald-600' },
            ].map(({ label, color }) => (
              <span key={label} className={`${color} text-white px-2 py-0.5 rounded-full`}>{label}</span>
            ))}
          </div>
          {/* Dark mode toggle */}
          <button
            onClick={onToggleDark}
            title="Toggle dark mode"
            className="ml-1 p-2 rounded-lg bg-slate-700 hover:bg-slate-600 transition-colors text-slate-200"
          >
            {darkMode ? '☀️' : '🌙'}
          </button>
        </div>
      </div>
    </header>
  )
}
