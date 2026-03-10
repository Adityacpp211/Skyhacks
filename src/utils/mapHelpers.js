// Leaflet map helper utilities
import L from 'leaflet';

// Dark tile layer
export function createDarkTileLayer() {
    return L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 19
    });
}

// SVG aircraft icon
export function createAircraftIcon(heading = 0, status = 'enroute') {
    const colors = {
        enroute: '#22d3ee',
        landing: '#fbbf24',
        takeoff: '#34d399',
        holding: '#f97316',
        diverted: '#ef4444',
        emergency: '#ef4444'
    };
    const color = colors[status] || '#6382ff';

    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="22" height="22" fill="${color}" style="transform: rotate(${heading}deg); filter: drop-shadow(0 0 4px ${color}80);">
    <path d="M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z"/>
  </svg>`;

    return L.divIcon({
        html: svg,
        className: 'aircraft-marker-icon ' + status,
        iconSize: [22, 22],
        iconAnchor: [11, 11]
    });
}

// Airport marker
export function createAirportIcon(status) {
    const colors = {
        critical: '#ef4444',
        severe: '#f97316',
        elevated: '#fbbf24',
        moderate: '#a78bfa',
        normal: '#34d399'
    };
    const color = colors[status] || '#6382ff';
    const glow = status === 'critical' || status === 'severe' ? `animation: pulse 1.5s infinite;` : '';

    return L.divIcon({
        html: `<div style="width:12px;height:12px;background:${color};border-radius:50%;border:2px solid rgba(255,255,255,0.3);box-shadow:0 0 8px ${color}80;${glow}"></div>`,
        className: '',
        iconSize: [12, 12],
        iconAnchor: [6, 6]
    });
}

// Flight popup
export function createFlightPopup(flight) {
    return `
    <div class="popup-content">
      <div class="popup-callsign">${flight.callsign}</div>
      <div class="popup-row"><span class="label">Airline</span><span class="value">${flight.airline}</span></div>
      <div class="popup-row"><span class="label">Aircraft</span><span class="value">${flight.aircraft}</span></div>
      <div class="popup-row"><span class="label">Route</span><span class="value">${flight.origin} → ${flight.destination}</span></div>
      <div class="popup-row"><span class="label">Altitude</span><span class="value">${flight.altitude.toLocaleString()} ft</span></div>
      <div class="popup-row"><span class="label">Speed</span><span class="value">${flight.speed} kts</span></div>
      <div class="popup-row"><span class="label">Heading</span><span class="value">${Math.round(flight.heading)}°</span></div>
      <div class="popup-row"><span class="label">Status</span><span class="value" style="text-transform:capitalize">${flight.status}</span></div>
      <div class="popup-row"><span class="label">Fuel</span><span class="value">${flight.fuelRemaining}%</span></div>
    </div>
  `;
}

// Airport popup
export function createAirportPopup(airport) {
    const statusColors = {
        critical: '#ef4444',
        severe: '#f97316',
        elevated: '#fbbf24',
        moderate: '#a78bfa',
        normal: '#34d399'
    };
    return `
    <div class="popup-content">
      <div class="popup-callsign">${airport.code} — ${airport.name}</div>
      <div class="popup-row"><span class="label">Status</span><span class="value" style="color:${statusColors[airport.status]};text-transform:capitalize">${airport.status}</span></div>
      <div class="popup-row"><span class="label">Cancellations</span><span class="value">${airport.cancellations}%</span></div>
      <div class="popup-row"><span class="label">Avg Delay</span><span class="value">${airport.avgDelay} min</span></div>
      <div class="popup-row"><span class="label">Active Flights</span><span class="value">${airport.flights}</span></div>
      <div class="popup-row"><span class="label">Runways</span><span class="value">${airport.runways}</span></div>
    </div>
  `;
}

// Create a map instance
export function initMap(containerId, center = [25, 55], zoom = 3) {
    const map = L.map(containerId, {
        zoomControl: true,
        attributionControl: true,
    }).setView(center, zoom);

    createDarkTileLayer().addTo(map);
    return map;
}
