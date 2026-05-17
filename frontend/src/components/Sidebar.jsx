// frontend/src/components/Sidebar.jsx
import { MapPin, BarChart2, AlertTriangle, Users, ChevronRight } from 'lucide-react'
import { getAQIColor, getAQILabel } from '../utils/aqiColors.js'

const SENSOR_NAMES = {
  1: 'Silk Board',
  2: 'Peenya',
  3: 'BTM Layout',
  4: 'Hebbal',
  5: 'Jayanagar',
}

export default function Sidebar({ activeSensor, onSensorChange, stats }) {
  const sensors = stats
    ? {
        avg: stats.average_aqi,
        max: stats.max_aqi,
        active: stats.active_sensor_count,
      }
    : {}

  return (
    <aside className="w-56 bg-white border-r border-slate-200 flex flex-col shrink-0 overflow-y-auto">
      {/* City summary */}
      <div className="p-4 border-b border-slate-100">
        <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
          City Overview
        </p>
        {stats ? (
          <div className="space-y-1.5">
            <StatRow
              icon={<BarChart2 className="w-3.5 h-3.5 text-slate-400" />}
              label="Avg AQI"
              value={stats.average_aqi?.toFixed(1) ?? '—'}
              color={getAQIColor(stats.average_aqi)}
            />
            <StatRow
              icon={<AlertTriangle className="w-3.5 h-3.5 text-slate-400" />}
              label="Max AQI"
              value={stats.max_aqi?.toFixed(1) ?? '—'}
              color={getAQIColor(stats.max_aqi)}
            />
            <StatRow
              icon={<Users className="w-3.5 h-3.5 text-slate-400" />}
              label="High Risk Pop"
              value={stats.high_risk_population?.toLocaleString() ?? '0'}
              color="#e11d48"
            />
          </div>
        ) : (
          <div className="animate-pulse space-y-2">
            {[1,2,3].map(i => (
              <div key={i} className="h-4 bg-slate-100 rounded w-full" />
            ))}
          </div>
        )}
      </div>

      {/* Sensor picker */}
      <div className="p-4 flex-1">
        <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
          Monitoring Stations
        </p>
        <div className="space-y-1">
          {Object.entries(SENSOR_NAMES).map(([id, name]) => {
            const sId   = parseInt(id)
            const isActive = sId === activeSensor
            return (
              <button
                key={sId}
                onClick={() => onSensorChange(sId)}
                className={`w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-left
                  transition-colors text-sm
                  ${isActive
                    ? 'bg-emerald-50 text-emerald-800 font-semibold'
                    : 'text-slate-600 hover:bg-slate-50'
                  }`}
              >
                <div className="flex items-center gap-2 min-w-0">
                  <MapPin className={`w-3.5 h-3.5 shrink-0 ${isActive ? 'text-emerald-500' : 'text-slate-400'}`} />
                  <span className="truncate">{name}</span>
                </div>
                {isActive && <ChevronRight className="w-3.5 h-3.5 text-emerald-400 shrink-0" />}
              </button>
            )
          })}
        </div>
      </div>

      {/* Data freshness */}
      {stats?.data_freshness_minutes !== undefined && (
        <div className="px-4 pb-4 text-center">
          <p className="text-[10px] text-slate-400">
            Data age: {stats.data_freshness_minutes} min
          </p>
        </div>
      )}
    </aside>
  )
}

function StatRow({ icon, label, value, color }) {
  return (
    <div className="flex items-center justify-between">
      <div className="flex items-center gap-1.5 text-xs text-slate-500">
        {icon}
        {label}
      </div>
      <span className="text-xs font-bold" style={{ color }}>
        {value}
      </span>
    </div>
  )
}
