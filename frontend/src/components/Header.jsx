// frontend/src/components/Header.jsx
import { RefreshCw, Wind, Activity } from 'lucide-react'

export default function Header({ online, lastSync, onSync, onToggleSidebar }) {
  const syncTime = lastSync
    ? lastSync.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
    : null

  return (
    <header className="h-14 bg-slate-900 flex items-center justify-between px-4 shrink-0 z-50">
      {/* Left: logo + title */}
      <div className="flex items-center gap-3">
        <button
          onClick={onToggleSidebar}
          className="text-slate-400 hover:text-white p-1 rounded transition-colors"
          title="Toggle sidebar"
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        <div className="flex items-center gap-2">
          <div className="w-7 h-7 bg-emerald-500 rounded-lg flex items-center justify-center">
            <Wind className="w-4 h-4 text-white" />
          </div>
          <div>
            <p className="text-white text-sm font-semibold leading-none">AQI Intelligence</p>
            <p className="text-slate-400 text-[10px] leading-none mt-0.5">Bengaluru · Government Decision Support</p>
          </div>
        </div>
      </div>

      {/* Right: status + sync */}
      <div className="flex items-center gap-3">
        {/* Backend status */}
        <div className="flex items-center gap-1.5">
          <span className={`w-2 h-2 rounded-full ${online ? 'bg-emerald-400 animate-pulse' : 'bg-red-400'}`} />
          <span className="text-xs text-slate-300">
            {online ? 'Backend Online' : 'Backend Offline'}
          </span>
        </div>

        {/* Last sync */}
        {syncTime && (
          <span className="text-xs text-slate-500 hidden sm:block">
            Synced {syncTime}
          </span>
        )}

        {/* Sync button */}
        <button
          onClick={onSync}
          className="flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-500
                     text-white text-xs font-medium px-3 py-1.5 rounded-lg transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Sync
        </button>

        {/* Live indicator */}
        <div className="flex items-center gap-1 bg-slate-800 px-2 py-1 rounded-lg">
          <Activity className="w-3.5 h-3.5 text-emerald-400" />
          <span className="text-xs text-slate-300">Live · 30s</span>
        </div>
      </div>
    </header>
  )
}
