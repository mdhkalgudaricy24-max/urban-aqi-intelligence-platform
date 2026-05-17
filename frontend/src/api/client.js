// frontend/src/api/client.js
import axios from 'axios'

const BASE = 'http://127.0.0.1:8000/api/v1'

const api = axios.create({
  baseURL: BASE,
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
})

// ── GeoJSON layers ──────────────────────────────────────────────────────────
export const fetchWards   = () => api.get('/geo/wards')
export const fetchSensors = () => api.get('/geo/sensors')

// ── Hotspots ────────────────────────────────────────────────────────────────
export const fetchHotspots  = () => api.get('/hotspots/latest')
export const detectHotspots = (params = {}) =>
  api.post('/hotspots/detect', {
    aqi_threshold: params.aqi_threshold ?? 80,
    eps_km:        params.eps_km        ?? 15,
    min_samples:   params.min_samples   ?? 1,
  })

// ── Forecasts ───────────────────────────────────────────────────────────────
export const fetchForecast = (sensorId = 1) =>
  api.get(`/forecasts/sensor/${sensorId}`)

// ── Exposure ────────────────────────────────────────────────────────────────
export const fetchExposure = () => api.get('/exposure/summary')

// ── Live stats (KPI cards) ──────────────────────────────────────────────────
export const fetchLiveStats = () => api.get('/stats/live')

// ── Advisory chatbot ────────────────────────────────────────────────────────
export const fetchAdvisoryStatus  = () => api.get('/advisory/status')
export const sendAdvisoryMessage  = (message, sensor_id = null) =>
  api.post('/advisory/ask', { message, sensor_id })

export default api
