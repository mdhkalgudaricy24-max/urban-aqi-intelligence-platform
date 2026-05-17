// frontend/src/components/StatsPanel.jsx
import { Wind, AlertTriangle, Users, Activity } from 'lucide-react'
import { getAQIColor, getAQILabel, getAQIBadgeClass } from '../utils/aqiColors.js'

function KPICard({ icon, title, value, sub, accent, loading, badge }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
      <div className="flex items-center justify-between mb-3">
        <div
          className="w-9 h-9 rounded-lg flex items-center justify-center"
          style={{ backgroundColor: accent + '22' }}
        >
          <span style={{ color: accent }}>{icon}</span>
        </div>
        {badge && (
          <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${badge}`}>
            {getAQILabel(value)}
          </span>
        )}
      </div>

      {loading ? (
        <div className="animate-pulse space-y-2">
          <div className="h-7 bg-slate-100 rounded w-20" />
          <div className="h-3 bg-slate-100 rounded w-28" />
        </div>
      ) : (
        <>
          <p
            className="text-2xl font-bold tracking-tight"
            style={{ color: accent }}
          >
            {value ?? '—'}
          </p>
          <p className="text-xs text-slate-500 mt-1">{title}</p>
          {sub && <p className="text-[10px] text-slate-400 mt-0.5">{sub}</p>}
        </>
      )}
    </div>
  )
}

export default function StatsPanel({ stats, loading, error }) {
  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-xl p-3 text-xs text-red-700">
        ⚠ Stats unavailable — {error}
      </div>
    )
  }

  const avgAQI   = stats?.average_aqi
  const maxAQI   = stats?.max_aqi
  const highRisk = stats?.high_risk_population
  const active   = stats?.active_sensor_count
  const total    = stats?.sensor_count

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      <KPICard
        icon={<Wind className="w-5 h-5" />}
        title="City Average AQI"
        value={avgAQI?.toFixed(1)}
        sub={`Category: ${getAQILabel(avgAQI)}`}
        accent={getAQIColor(avgAQI)}
        loading={loading}
        badge={getAQIBadgeClass(getAQILabel(avgAQI))}
      />
      <KPICard
        icon={<AlertTriangle className="w-5 h-5" />}
        title="Highest AQI Station"
        value={maxAQI?.toFixed(1)}
        sub={stats?.max_aqi_sensor_name ?? ''}
        accent={getAQIColor(maxAQI)}
        loading={loading}
      />
      <KPICard
        icon={<Users className="w-5 h-5" />}
        title="High-Risk Population"
        value={highRisk?.toLocaleString()}
        sub={`of ${stats?.total_population?.toLocaleString() ?? '—'} monitored`}
        accent="#e11d48"
        loading={loading}
      />
      <KPICard
        icon={<Activity className="w-5 h-5" />}
        title="Active Sensors"
        value={active !== undefined ? `${active} / ${total}` : '—'}
        sub={`Updated ${stats?.data_freshness_minutes ?? '—'} min ago`}
        accent="#0ea5e9"
        loading={loading}
      />
    </div>
  )
}
