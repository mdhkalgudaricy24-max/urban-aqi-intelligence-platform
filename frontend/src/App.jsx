// frontend/src/App.jsx
import { useState, useCallback } from 'react'
import Header       from './components/Header.jsx'
import Sidebar      from './components/Sidebar.jsx'
import AQIMap       from './components/AQIMap.jsx'
import StatsPanel   from './components/StatsPanel.jsx'
import ForecastChart from './components/ForecastChart.jsx'
import AdvisoryChat  from './components/AdvisoryChat.jsx'
import { usePolling } from './hooks/usePolling.js'
import {
  fetchWards, fetchSensors, fetchHotspots,
  fetchLiveStats, fetchForecast,
} from './api/client.js'

const POLL_MS = 30_000   // 30 s live refresh

export default function App() {
  const [activeSensor,  setActiveSensor]  = useState(1)
  const [selectedWard,  setSelectedWard]  = useState(null)
  const [sidebarOpen,   setSidebarOpen]   = useState(true)
  const [lastSync,      setLastSync]      = useState(null)

  // ── Live data feeds ────────────────────────────────────────────────────────
  const wardsFn   = useCallback(fetchWards,   [])
  const sensorsFn = useCallback(fetchSensors, [])
  const hotsFn    = useCallback(fetchHotspots,[])
  const statsFn   = useCallback(fetchLiveStats,[])
  const fcastFn   = useCallback(() => fetchForecast(activeSensor), [activeSensor])

  const wards    = usePolling(wardsFn,   POLL_MS)
  const sensors  = usePolling(sensorsFn, POLL_MS)
  const hotspots = usePolling(hotsFn,    POLL_MS)
  const stats    = usePolling(statsFn,   POLL_MS)
  const forecast = usePolling(fcastFn,   POLL_MS)

  // ── Manual refresh ─────────────────────────────────────────────────────────
  const handleSync = () => {
    wards.refresh()
    sensors.refresh()
    hotspots.refresh()
    stats.refresh()
    forecast.refresh()
    setLastSync(new Date())
  }

  const backendOnline = !wards.error

  return (
    <div className="flex flex-col h-screen bg-slate-50 overflow-hidden">
      {/* ── Header ─────────────────────────────────────────────────────────── */}
      <Header
        online={backendOnline}
        lastSync={lastSync}
        onSync={handleSync}
        onToggleSidebar={() => setSidebarOpen(o => !o)}
      />

      <div className="flex flex-1 overflow-hidden">
        {/* ── Sidebar ─────────────────────────────────────────────────────── */}
        {sidebarOpen && (
          <Sidebar
            activeSensor={activeSensor}
            onSensorChange={setActiveSensor}
            selectedWard={selectedWard}
            stats={stats.data}
          />
        )}

        {/* ── Main content ────────────────────────────────────────────────── */}
        <main className="flex-1 overflow-y-auto p-4 space-y-4">

          {/* KPI stat cards */}
          <StatsPanel
            stats={stats.data}
            loading={stats.loading}
            error={stats.error}
          />

          {/* Map + Chatbot row */}
          <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">

            {/* Map — spans 2 cols on XL */}
            <div className="xl:col-span-2 bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden h-[540px]">
              <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100">
                <h2 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                  Live AQI Map — Bengaluru Wards
                </h2>
                {wards.loading && (
                  <span className="text-xs text-slate-400 animate-pulse">Loading…</span>
                )}
              </div>
              <div className="h-[490px]">
                <AQIMap
                  wardsData={wards.data}
                  sensorsData={sensors.data}
                  hotspotsData={hotspots.data}
                  onWardClick={setSelectedWard}
                />
              </div>
            </div>

            {/* Advisory Chatbot */}
            <div className="bg-white rounded-xl shadow-sm border border-slate-200 flex flex-col h-[540px]">
              <AdvisoryChat activeSensor={activeSensor} />
            </div>
          </div>

          {/* Forecast chart */}
          <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-4">
            <ForecastChart
              forecast={forecast.data}
              loading={forecast.loading}
              error={forecast.error}
              sensorId={activeSensor}
              onSensorChange={setActiveSensor}
            />
          </div>

          {/* Selected ward info */}
          {selectedWard && (
            <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 text-sm text-blue-800">
              <span className="font-semibold">Selected Ward:</span>{' '}
              {selectedWard.ward_name} —{' '}
              AQI {selectedWard.aqi ? selectedWard.aqi.toFixed(1) : 'No Data'} |{' '}
              Population {selectedWard.population?.toLocaleString()}{' '}
              <button
                onClick={() => setSelectedWard(null)}
                className="ml-3 text-blue-500 hover:text-blue-700 font-medium"
              >
                ✕ Clear
              </button>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}
