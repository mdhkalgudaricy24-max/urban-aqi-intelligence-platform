// frontend/src/components/AQIMap.jsx
import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { getAQIColor, getAQILabel, getAQIOpacity, getHotspotColor } from '../utils/aqiColors.js'

// Fix Leaflet default icon path broken by Vite bundling
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const BENGALURU_CENTER = [12.9716, 77.5946]
const INITIAL_ZOOM     = 11

// ── Custom sensor icon ──────────────────────────────────────────────────────
function sensorIcon(aqi) {
  const color = getAQIColor(aqi)
  const svg   = `<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28">
    <circle cx="14" cy="14" r="10" fill="${color}" stroke="white" stroke-width="2.5"/>
    <circle cx="14" cy="14" r="4"  fill="white"/>
  </svg>`
  return L.divIcon({
    className: '',
    html: svg,
    iconSize:   [28, 28],
    iconAnchor: [14, 14],
  })
}

// ── Legend control ──────────────────────────────────────────────────────────
function addLegend(map) {
  const legend = L.control({ position: 'bottomright' })
  legend.onAdd = () => {
    const div = L.DomUtil.create('div', '')
    div.style.cssText = `
      background:rgba(255,255,255,0.95);padding:10px 14px;border-radius:10px;
      box-shadow:0 2px 12px rgba(0,0,0,0.15);font-family:sans-serif;font-size:11px;min-width:130px;
    `
    div.innerHTML = `
      <p style="font-weight:700;margin:0 0 7px;color:#374151">CPCB AQI Scale</p>
      ${[
        ['#55A84F','Good','0–50'],
        ['#A3C853','Satisfactory','51–100'],
        ['#FFF833','Moderate','101–200'],
        ['#F29C33','Poor','201–300'],
        ['#E93F33','Very Poor','301–400'],
        ['#AF2D24','Severe','400+'],
        ['#9ca3af','No Data','—'],
      ].map(([c, l, r]) => `
        <div style="display:flex;align-items:center;gap:7px;margin:3px 0">
          <span style="width:13px;height:13px;border-radius:3px;background:${c};display:inline-block;border:1px solid #ccc"></span>
          <span style="color:#374151">${l}</span>
          <span style="color:#9ca3af;margin-left:auto">${r}</span>
        </div>
      `).join('')}
    `
    return div
  }
  legend.addTo(map)
}


export default function AQIMap({ wardsData, sensorsData, hotspotsData, onWardClick }) {
  const containerRef = useRef(null)
  const mapRef       = useRef(null)
  const layersRef    = useRef({ wards: null, sensors: null, hotspots: null })

  // ── Init map once ─────────────────────────────────────────────────────────
  useEffect(() => {
    if (mapRef.current) return
    const map = L.map(containerRef.current, {
      center: BENGALURU_CENTER,
      zoom:   INITIAL_ZOOM,
      zoomControl: true,
    })
    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
      attribution: '© OpenStreetMap contributors © CARTO',
      maxZoom: 18,
    }).addTo(map)
    addLegend(map)
    mapRef.current = map
    return () => { map.remove(); mapRef.current = null }
  }, [])

  // ── Ward choropleth ───────────────────────────────────────────────────────
  useEffect(() => {
    const map = mapRef.current
    if (!map || !wardsData) return

    if (layersRef.current.wards) {
      layersRef.current.wards.remove()
    }

    layersRef.current.wards = L.geoJSON(wardsData, {
      style: (feature) => {
        const aqi = feature.properties?.aqi
        return {
          fillColor:   getAQIColor(aqi),
          fillOpacity: getAQIOpacity(aqi),
          color:       '#64748b',
          weight:      0.8,
          opacity:     0.6,
        }
      },
      onEachFeature: (feature, layer) => {
        const p   = feature.properties
        const aqi = p?.aqi
        const cat = getAQILabel(aqi)

        // Tooltip on hover
        layer.bindTooltip(
          `<div style="font-family:sans-serif;font-size:12px;padding:2px 4px">
            <strong>${p?.ward_name ?? 'Unknown Ward'}</strong><br/>
            AQI: <span style="color:${getAQIColor(aqi)};font-weight:bold">
              ${aqi ? aqi.toFixed(1) : 'No Data'}
            </span> — ${cat}<br/>
            Pop: ${p?.population?.toLocaleString() ?? '—'}
          </div>`,
          { sticky: true, opacity: 0.95 }
        )

        // Popup on click
        layer.on('click', () => {
          layer.bindPopup(
            `<div style="font-family:sans-serif;min-width:160px">
              <p style="font-weight:700;margin:0 0 6px;font-size:13px">${p?.ward_name}</p>
              <table style="font-size:11px;width:100%;border-collapse:collapse">
                <tr><td style="color:#64748b">AQI</td>
                    <td style="font-weight:bold;color:${getAQIColor(aqi)}">${aqi ? aqi.toFixed(1) : '—'}</td></tr>
                <tr><td style="color:#64748b">Category</td><td>${cat}</td></tr>
                <tr><td style="color:#64748b">Population</td><td>${p?.population?.toLocaleString()}</td></tr>
                <tr><td style="color:#64748b">Source</td><td>${p?.source_sensor ?? '—'}</td></tr>
                <tr><td style="color:#64748b">Interpolated</td><td>${p?.is_interpolated ? 'Yes' : 'No'}</td></tr>
              </table>
            </div>`
          ).openPopup()
          onWardClick?.(p)
        })

        // Hover highlight
        layer.on('mouseover', () => layer.setStyle({ weight: 2, color: '#1e293b' }))
        layer.on('mouseout',  () => layer.setStyle({ weight: 0.8, color: '#64748b' }))
      },
    }).addTo(map)
  }, [wardsData, onWardClick])

  // ── Sensor markers ────────────────────────────────────────────────────────
  useEffect(() => {
    const map = mapRef.current
    if (!map || !sensorsData) return

    if (layersRef.current.sensors) {
      layersRef.current.sensors.remove()
    }

    layersRef.current.sensors = L.geoJSON(sensorsData, {
      pointToLayer: (feature, latlng) => {
        const aqi = feature.properties?.aqi
        return L.marker(latlng, { icon: sensorIcon(aqi) })
      },
      onEachFeature: (feature, layer) => {
        const p = feature.properties
        layer.bindPopup(
          `<div style="font-family:sans-serif;min-width:150px">
            <p style="font-weight:700;margin:0 0 5px;font-size:12px">📡 ${p.name}</p>
            <table style="font-size:11px;width:100%">
              <tr><td style="color:#64748b">AQI</td>
                  <td style="font-weight:bold;color:${getAQIColor(p.aqi)}">${p.aqi?.toFixed(1) ?? '—'}</td></tr>
              <tr><td style="color:#64748b">PM2.5</td><td>${p.pm25?.toFixed(1) ?? '—'} µg/m³</td></tr>
              <tr><td style="color:#64748b">PM10</td><td>${p.pm10?.toFixed(1) ?? '—'} µg/m³</td></tr>
              <tr><td style="color:#64748b">Updated</td><td>${p.updated_at ? new Date(p.updated_at).toLocaleTimeString('en-IN') : '—'}</td></tr>
            </table>
          </div>`
        )
        layer.bindTooltip(`<b>${p.name}</b><br/>AQI ${p.aqi?.toFixed(1) ?? 'No Data'}`, { sticky: true })
      },
    }).addTo(map)
  }, [sensorsData])

  // ── Hotspot overlay ───────────────────────────────────────────────────────
  useEffect(() => {
    const map = mapRef.current
    if (!map || !hotspotsData) return

    if (layersRef.current.hotspots) {
      layersRef.current.hotspots.remove()
    }

    layersRef.current.hotspots = L.geoJSON(hotspotsData, {
      style: (feature) => {
        const sev = feature.properties?.severity
        return {
          fillColor:   getHotspotColor(sev),
          fillOpacity: 0.25,
          color:       getHotspotColor(sev),
          weight:      2,
          opacity:     0.8,
          dashArray:   '5, 4',
        }
      },
      onEachFeature: (feature, layer) => {
        const p = feature.properties
        layer.bindTooltip(
          `<div style="font-family:sans-serif;font-size:11px">
            <strong>🔴 Pollution Hotspot</strong><br/>
            Severity: ${p.severity}<br/>
            Affected: ${p.affected_population?.toLocaleString()} people<br/>
            Detected: ${p.detected_at ? new Date(p.detected_at).toLocaleTimeString('en-IN') : '—'}
          </div>`,
          { sticky: true }
        )
      },
    }).addTo(map)
  }, [hotspotsData])

  return (
    <div ref={containerRef} className="w-full h-full" />
  )
}
