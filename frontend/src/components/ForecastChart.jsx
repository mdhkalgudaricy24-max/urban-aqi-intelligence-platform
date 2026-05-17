// frontend/src/components/ForecastChart.jsx
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine, Legend,
} from 'recharts'
import { TrendingUp, Loader } from 'lucide-react'
import { getAQIColor, getAQILabel } from '../utils/aqiColors.js'

const SENSORS = [
  { id: 11, name: 'Silk Board' },
  { id: 12, name: 'Peenya' },
  { id: 13, name: 'BTM Layout' },
  { id: 14, name: 'Hebbal' },
  { id: 15, name: 'Jayanagar' },
]

// ── Custom tooltip ────────────────────────────────────────────────────────────
function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const aqi = payload[0]?.value
  return (
    <div className="bg-white border border-slate-200 rounded-lg shadow-lg p-3 text-xs">
      <p className="font-semibold text-slate-700 mb-1">{label}</p>
      <p className="font-bold" style={{ color: getAQIColor(aqi) }}>
        AQI {aqi?.toFixed(1)} — {getAQILabel(aqi)}
      </p>
      {payload[1] && (
        <p className="text-slate-400 mt-0.5">
          Range {payload[1]?.value?.toFixed(1)} – {payload[2]?.value?.toFixed(1)}
        </p>
      )}
    </div>
  )
}

function AQIThresholdLines() {
  const lines = [
    { y: 50,  label: 'Good',         color: '#55A84F' },
    { y: 100, label: 'Satisfactory', color: '#A3C853' },
    { y: 200, label: 'Moderate',     color: '#FFF833' },
    { y: 300, label: 'Poor',         color: '#F29C33' },
  ]
  return lines.map(({ y, label, color }) => (
    <ReferenceLine
      key={y}
      y={y}
      stroke={color}
      strokeDasharray="4 3"
      strokeWidth={1}
      label={{ value: label, position: 'insideTopRight', fontSize: 9, fill: '#94a3b8' }}
    />
  ))
}

export default function ForecastChart({ forecast, loading, error, sensorId, onSensorChange }) {
  // Prepare chart data
  const chartData = (forecast?.forecast ?? []).map((pt, i) => {
    const ts = new Date(pt.timestamp)
    return {
      hour:  i === 0 ? 'Now+1h' : `+${i + 1}h`,
      time:  ts.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }),
      aqi:   pt.predicted_aqi,
      upper: pt.confidence_upper,
      lower: pt.confidence_lower,
    }
  })

  const avgAQI = chartData.length
    ? chartData.reduce((s, d) => s + d.aqi, 0) / chartData.length
    : null

  return (
    <div>
      {/* Header row */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <TrendingUp className="w-4 h-4 text-blue-500" />
          <h2 className="text-sm font-semibold text-slate-700">
            24-Hour AQI Forecast
          </h2>
          {avgAQI && (
            <span
              className="text-xs font-bold px-2 py-0.5 rounded-full text-white ml-2"
              style={{ backgroundColor: getAQIColor(avgAQI) }}
            >
              Avg {avgAQI.toFixed(1)}
            </span>
          )}
          {forecast?.forecast?.[0]?.confidence_level && (
            <span className="text-[10px] text-slate-400 ml-1">
              ({forecast.forecast[0].confidence_level})
            </span>
          )}
        </div>

        {/* Sensor picker */}
        <select
          value={sensorId}
          onChange={e => onSensorChange(parseInt(e.target.value))}
          className="text-xs border border-slate-200 rounded-lg px-2 py-1.5
                     text-slate-600 focus:outline-none focus:ring-1 focus:ring-blue-300"
        >
          {SENSORS.map(s => (
            <option key={s.id} value={s.id}>{s.name}</option>
          ))}
        </select>
      </div>

      {/* Chart area */}
      {loading ? (
        <div className="h-52 flex items-center justify-center">
          <Loader className="w-6 h-6 text-slate-300 animate-spin" />
        </div>
      ) : error ? (
        <div className="h-52 flex items-center justify-center text-xs text-red-400">
          ⚠ Forecast unavailable — {error}
        </div>
      ) : chartData.length === 0 ? (
        <div className="h-52 flex items-center justify-center text-xs text-slate-400">
          No forecast data. Run python scripts/fetch_history.py first.
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={220}>
          <AreaChart data={chartData} margin={{ top: 5, right: 10, left: -10, bottom: 0 }}>
            <defs>
              <linearGradient id="aqiGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%"  stopColor="#3b82f6" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.02} />
              </linearGradient>
              <linearGradient id="bandGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%"  stopColor="#94a3b8" stopOpacity={0.15} />
                <stop offset="95%" stopColor="#94a3b8" stopOpacity={0.02} />
              </linearGradient>
            </defs>

            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis
              dataKey="time"
              tick={{ fontSize: 10, fill: '#94a3b8' }}
              interval={3}
              tickLine={false}
              axisLine={false}
            />
            <YAxis
              tick={{ fontSize: 10, fill: '#94a3b8' }}
              tickLine={false}
              axisLine={false}
              domain={[0, 'dataMax + 30']}
            />
            <Tooltip content={<CustomTooltip />} />
            <AQIThresholdLines />

            {/* Confidence band */}
            <Area
              type="monotone"
              dataKey="upper"
              stroke="none"
              fill="url(#bandGradient)"
              fillOpacity={1}
              name="Upper Bound"
              dot={false}
              activeDot={false}
              legendType="none"
            />
            <Area
              type="monotone"
              dataKey="lower"
              stroke="none"
              fill="white"
              fillOpacity={1}
              name="Lower Bound"
              dot={false}
              activeDot={false}
              legendType="none"
            />

            {/* Main AQI line */}
            <Area
              type="monotone"
              dataKey="aqi"
              stroke="#3b82f6"
              strokeWidth={2}
              fill="url(#aqiGradient)"
              dot={false}
              activeDot={{ r: 4, fill: '#3b82f6' }}
              name="Predicted AQI"
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  )
}
