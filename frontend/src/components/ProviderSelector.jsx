const ALL_PROVIDERS = [
  { key: 'aws',          label: 'AWS',          color: '#FF9900', ring: 'ring-amber-400',   activeText: 'text-amber-700',   activeBg: 'bg-amber-50   border-amber-400' },
  { key: 'azure',        label: 'Azure',        color: '#0078D4', ring: 'ring-blue-400',    activeText: 'text-blue-700',    activeBg: 'bg-blue-50    border-blue-400' },
  { key: 'gcp',          label: 'GCP',          color: '#34A853', ring: 'ring-green-400',   activeText: 'text-green-700',   activeBg: 'bg-green-50   border-green-400' },
  { key: 'digitalocean', label: 'DigitalOcean', color: '#0080FF', ring: 'ring-sky-400',     activeText: 'text-sky-700',     activeBg: 'bg-sky-50     border-sky-400' },
  { key: 'oracle',       label: 'Oracle',       color: '#F80000', ring: 'ring-red-400',     activeText: 'text-red-700',     activeBg: 'bg-red-50     border-red-400' },
  { key: 'ibm',          label: 'IBM',          color: '#1261FE', ring: 'ring-indigo-400',  activeText: 'text-indigo-700',  activeBg: 'bg-indigo-50  border-indigo-400' },
  { key: 'linode',       label: 'Linode',       color: '#02B159', ring: 'ring-emerald-400', activeText: 'text-emerald-700', activeBg: 'bg-emerald-50 border-emerald-400' },
]

const PRESETS = [
  { label: 'All',      keys: ALL_PROVIDERS.map(p => p.key) },
  { label: 'Big 3',   keys: ['aws', 'azure', 'gcp'] },
  { label: 'Budget',  keys: ['digitalocean', 'linode', 'oracle'] },
  { label: 'Top 5',   keys: ['aws', 'azure', 'gcp', 'digitalocean', 'linode'] },
]

export default function ProviderSelector({ selected, onChange }) {
  const MIN_SELECT = 1

  function toggle(key) {
    if (selected.includes(key)) {
      if (selected.length <= MIN_SELECT) return   // prevent deselecting last one
      onChange(selected.filter(k => k !== key))
    } else {
      onChange([...selected, key])
    }
  }

  function applyPreset(keys) {
    onChange(keys)
  }

  return (
    <div className="bg-white border border-slate-200 rounded-2xl shadow-sm px-4 py-3 mb-5">
      <div className="flex flex-wrap items-center gap-3">
        {/* Label */}
        <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide whitespace-nowrap">
          Compare:
        </span>

        {/* Provider toggle pills */}
        <div className="flex flex-wrap gap-2 flex-1">
          {ALL_PROVIDERS.map(p => {
            const active = selected.includes(p.key)
            return (
              <button
                key={p.key}
                onClick={() => toggle(p.key)}
                title={active && selected.length <= MIN_SELECT ? 'At least one provider must be selected' : (active ? `Remove ${p.label}` : `Add ${p.label}`)}
                className={[
                  'flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border transition-all',
                  active
                    ? `${p.activeBg} ring-1 ${p.ring} ${p.activeText} shadow-sm`
                    : 'bg-slate-50 border-slate-200 text-slate-400 hover:border-slate-400 hover:text-slate-600',
                  active && selected.length <= MIN_SELECT ? 'cursor-not-allowed opacity-70' : 'cursor-pointer',
                ].join(' ')}
              >
                {/* Color dot */}
                <span
                  className="w-2 h-2 rounded-full flex-shrink-0"
                  style={{ background: active ? p.color : '#cbd5e1' }}
                />
                {p.label}
                {active && (
                  <span className="text-slate-400 font-normal leading-none">✕</span>
                )}
              </button>
            )
          })}
        </div>

        {/* Divider */}
        <div className="h-6 w-px bg-slate-200 hidden sm:block" />

        {/* Presets */}
        <div className="flex items-center gap-1 flex-wrap">
          <span className="text-xs text-slate-400 mr-1 hidden sm:inline">Quick:</span>
          {PRESETS.map(preset => {
            const isActive = preset.keys.length === selected.length &&
              preset.keys.every(k => selected.includes(k))
            return (
              <button
                key={preset.label}
                onClick={() => applyPreset(preset.keys)}
                className={[
                  'px-2.5 py-1 rounded-lg text-xs font-medium border transition-all',
                  isActive
                    ? 'bg-slate-800 text-white border-slate-800'
                    : 'bg-white text-slate-500 border-slate-200 hover:border-slate-400 hover:text-slate-700',
                ].join(' ')}
              >
                {preset.label}
              </button>
            )
          })}
        </div>

        {/* Count badge */}
        <span className="text-xs text-slate-400 whitespace-nowrap ml-auto">
          <span className="font-bold text-slate-700">{selected.length}</span> of {ALL_PROVIDERS.length} shown
        </span>
      </div>
    </div>
  )
}

export { ALL_PROVIDERS }
