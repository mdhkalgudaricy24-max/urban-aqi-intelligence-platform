// frontend/src/utils/aqiColors.js

/**
 * CPCB India AQI colour mapping.
 * Used by the map, stats panel, hotspot overlay, and forecast chart.
 */

export const AQI_LEVELS = [
  { label: 'Good',         min:   0, max:  50,  hex: '#55A84F', text: '#fff' },
  { label: 'Satisfactory', min:  51, max: 100,  hex: '#A3C853', text: '#333' },
  { label: 'Moderate',     min: 101, max: 200,  hex: '#FFF833', text: '#333' },
  { label: 'Poor',         min: 201, max: 300,  hex: '#F29C33', text: '#fff' },
  { label: 'Very Poor',    min: 301, max: 400,  hex: '#E93F33', text: '#fff' },
  { label: 'Severe',       min: 401, max: 9999, hex: '#AF2D24', text: '#fff' },
]

/**
 * Returns hex colour for a given AQI value.
 * @param {number|null} aqi
 */
export function getAQIColor(aqi) {
  if (aqi === null || aqi === undefined) return '#9ca3af'   // gray-400 = no data
  for (const level of AQI_LEVELS) {
    if (aqi >= level.min && aqi <= level.max) return level.hex
  }
  return '#AF2D24'
}

/**
 * Returns the CPCB category label.
 * @param {number|null} aqi
 */
export function getAQILabel(aqi) {
  if (aqi === null || aqi === undefined) return 'No Data'
  for (const level of AQI_LEVELS) {
    if (aqi >= level.min && aqi <= level.max) return level.label
  }
  return 'Severe'
}

/**
 * Returns opacity for the Leaflet polygon fill (higher AQI → more opaque).
 * @param {number|null} aqi
 */
export function getAQIOpacity(aqi) {
  if (!aqi) return 0.25
  return Math.min(0.80, 0.30 + (aqi / 500) * 0.50)
}

/**
 * Tailwind-compatible badge class string.
 * @param {string} label
 */
export function getAQIBadgeClass(label) {
  const map = {
    'Good':         'bg-green-100 text-green-800',
    'Satisfactory': 'bg-lime-100  text-lime-800',
    'Moderate':     'bg-yellow-100 text-yellow-800',
    'Poor':         'bg-orange-100 text-orange-800',
    'Very Poor':    'bg-red-100   text-red-800',
    'Severe':       'bg-rose-200  text-rose-900',
    'No Data':      'bg-gray-100  text-gray-500',
  }
  return map[label] ?? 'bg-gray-100 text-gray-500'
}

/**
 * Hotspot severity → hex colour.
 * @param {string} severity
 */
export function getHotspotColor(severity) {
  const map = {
    'Severe':    '#7f1d1d',
    'Very Poor': '#dc2626',
    'Moderate':  '#f97316',
    'Alert':     '#eab308',
  }
  return map[severity] ?? '#6b7280'
}
