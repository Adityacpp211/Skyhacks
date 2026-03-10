// Air Traffic Monitoring Module
import { getFlights, getFlightStats } from '../data/flights.js';
import { airports } from '../data/airports.js';
import { createBadgeHTML, statusBadge } from '../utils/formatters.js';
import { initMap, createAircraftIcon, createFlightPopup, createAirportIcon, createAirportPopup } from '../utils/mapHelpers.js';
import L from 'leaflet';

let trafficMap = null;
let aircraftMarkers = {};
let refreshInterval = null;

export function renderAirTraffic(container) {
    const stats = getFlightStats();
    const flights = getFlights();

    container.innerHTML = `
    <div class="animate-slide-up">
      <!-- Stats row -->
      <div class="grid-4" style="margin-bottom:var(--space-4)">
        <div class="stat-card blue">
          <span class="stat-label">Total Tracked</span>
          <span class="stat-value blue">${stats.total}</span>
        </div>
        <div class="stat-card green">
          <span class="stat-label">En Route</span>
          <span class="stat-value green">${stats.enroute}</span>
        </div>
        <div class="stat-card yellow">
          <span class="stat-label">Holding</span>
          <span class="stat-value yellow">${stats.holding}</span>
        </div>
        <div class="stat-card red">
          <span class="stat-label">Diverted</span>
          <span class="stat-value red">${stats.diverted}</span>
        </div>
      </div>

      <!-- Map -->
      <div class="card" style="padding:0;overflow:hidden;margin-bottom:var(--space-4)">
        <div class="card-header" style="padding:var(--space-3) var(--space-5)">
          <span class="card-title"><span class="icon">🛰️</span> Live ADS-B Traffic Map</span>
          <div style="display:flex;gap:var(--space-3);align-items:center">
            <span class="badge cyan animate-pulse">● LIVE FEED</span>
            <span style="font-size:var(--text-xs);color:var(--text-muted)">Updates every 3s</span>
          </div>
        </div>
        <div id="traffic-map" class="map-container full" style="border-radius:0;border:none;height:450px"></div>
      </div>

      <!-- Flight Table -->
      <div class="card">
        <div class="card-header">
          <span class="card-title"><span class="icon">📋</span> Flight Tracker</span>
          <span style="font-size:var(--text-xs);color:var(--text-muted)">${flights.length} flights tracked</span>
        </div>
        <div style="max-height:350px;overflow-y:auto">
          <table class="data-table" id="flight-table">
            <thead>
              <tr>
                <th>Callsign</th>
                <th>Airline</th>
                <th>Aircraft</th>
                <th>Route</th>
                <th>Alt (ft)</th>
                <th>Speed (kts)</th>
                <th>Status</th>
                <th>Fuel</th>
              </tr>
            </thead>
            <tbody>
              ${renderFlightRows(flights)}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;

    // Init map
    setTimeout(() => {
        if (trafficMap) { trafficMap.remove(); trafficMap = null; }
        trafficMap = initMap('traffic-map', [25, 55], 3);

        // Add airports
        airports.forEach(a => {
            L.marker([a.lat, a.lng], { icon: createAirportIcon(a.status) })
                .addTo(trafficMap)
                .bindPopup(createAirportPopup(a), { className: 'aircraft-popup' });
        });

        // Add flights
        updateMapMarkers();

        // Start refresh
        if (refreshInterval) clearInterval(refreshInterval);
        refreshInterval = setInterval(updateMapMarkers, 3000);
    }, 100);
}

function renderFlightRows(flights) {
    return flights.slice(0, 30).map(f => `
    <tr>
      <td style="font-family:var(--font-mono);font-weight:600;color:var(--accent-blue)">${f.callsign}</td>
      <td>${f.airline}</td>
      <td style="font-family:var(--font-mono);font-size:var(--text-xs)">${f.aircraft}</td>
      <td style="font-family:var(--font-mono)">${f.origin} → ${f.destination}</td>
      <td style="font-family:var(--font-mono)">${f.altitude.toLocaleString()}</td>
      <td style="font-family:var(--font-mono)">${f.speed}</td>
      <td>${createBadgeHTML(f.status)}</td>
      <td>
        <div style="display:flex;align-items:center;gap:var(--space-2)">
          <div class="progress-bar" style="width:50px">
            <div class="fill ${f.fuelRemaining > 50 ? 'green' : f.fuelRemaining > 25 ? 'yellow' : 'red'}" style="width:${f.fuelRemaining}%"></div>
          </div>
          <span style="font-family:var(--font-mono);font-size:var(--text-xs)">${f.fuelRemaining}%</span>
        </div>
      </td>
    </tr>
  `).join('');
}

function updateMapMarkers() {
    if (!trafficMap) return;
    const flights = getFlights();

    flights.forEach(f => {
        if (aircraftMarkers[f.id]) {
            // Update position
            aircraftMarkers[f.id].setLatLng([f.lat, f.lng]);
            aircraftMarkers[f.id].setIcon(createAircraftIcon(f.heading, f.status));
        } else {
            // Create marker
            const marker = L.marker([f.lat, f.lng], {
                icon: createAircraftIcon(f.heading, f.status)
            }).addTo(trafficMap)
                .bindPopup(createFlightPopup(f), { className: 'aircraft-popup' });
            aircraftMarkers[f.id] = marker;
        }
    });
}

export function cleanupAirTraffic() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
        refreshInterval = null;
    }
    if (trafficMap) {
        trafficMap.remove();
        trafficMap = null;
    }
    aircraftMarkers = {};
}
