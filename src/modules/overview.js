// Overview Dashboard Module
import { airports } from '../data/airports.js';
import { getFlights, getFlightStats } from '../data/flights.js';
import { sectors } from '../data/congestion.js';
import { getFleetHealthSummary } from '../data/health.js';
import { notams } from '../data/airspace.js';
import { createBadgeHTML, statusBadge, formatTime } from '../utils/formatters.js';
import { initMap, createAirportIcon, createAirportPopup } from '../utils/mapHelpers.js';
import L from 'leaflet';

let miniMap = null;

export function renderOverview(container) {
    const stats = getFlightStats();
    const healthSummary = getFleetHealthSummary();
    const criticalSectors = sectors.filter(s => s.severity >= 3.5);
    const activeAlerts = notams.filter(n => n.active);

    container.innerHTML = `
    <div class="animate-slide-up">
      <!-- KPI Cards -->
      <div class="grid-4" style="margin-bottom:var(--space-6)">
        <div class="stat-card blue">
          <span class="stat-label">Active Flights</span>
          <span class="stat-value blue">${stats.total}</span>
          <span class="stat-change neutral">↗ ${stats.enroute} en route · ${stats.holding} holding</span>
        </div>
        <div class="stat-card red">
          <span class="stat-label">Active Alerts</span>
          <span class="stat-value red">${activeAlerts.length}</span>
          <span class="stat-change up">↑ ${activeAlerts.filter(a => a.severity === 'critical').length} critical</span>
        </div>
        <div class="stat-card yellow">
          <span class="stat-label">Congestion Hotspots</span>
          <span class="stat-value yellow">${criticalSectors.length}</span>
          <span class="stat-change up">↑ Arabian Gulf · South China Sea</span>
        </div>
        <div class="stat-card green">
          <span class="stat-label">Fleet Health</span>
          <span class="stat-value green">${healthSummary.avgHealth}%</span>
          <span class="stat-change down">↓ ${healthSummary.caution} cautionary</span>
        </div>
      </div>

      <div class="grid-2" style="margin-bottom:var(--space-6)">
        <!-- Mini Map -->
        <div class="card" style="padding:0;overflow:hidden">
          <div class="card-header" style="padding:var(--space-4) var(--space-5)">
            <span class="card-title"><span class="icon">🗺️</span> Global Traffic Overview</span>
            <span class="badge blue">LIVE</span>
          </div>
          <div id="overview-map" class="map-container mini" style="border-radius:0;border:none"></div>
        </div>

        <!-- Intelligence Summary -->
        <div class="card">
          <div class="card-header">
            <span class="card-title"><span class="icon">📋</span> Intelligence Briefing</span>
            <span style="font-size:var(--text-xs);color:var(--text-muted)">March 2, 2026 23:38 IST</span>
          </div>
          <div style="font-size:var(--text-sm);color:var(--text-secondary);line-height:1.8">
            <p style="margin-bottom:var(--space-3)">
              <strong style="color:var(--accent-red)">⚠ Major Disruptions:</strong> Dubai (DXB) operations halted with 95% cancellation rate and 200-min avg delays. Bahrain (BAH) at 4.6 disruption index with 92% cancellations.
            </p>
            <p style="margin-bottom:var(--space-3)">
              <strong style="color:var(--accent-yellow)">🌍 Airspace Risks:</strong> Middle East elevated due to geopolitical tensions. US Northeast blizzard impacts. Arabian Gulf sectors at maximum congestion.
            </p>
            <p style="margin-bottom:var(--space-3)">
              <strong style="color:var(--accent-cyan)">🧭 Rerouting Active:</strong> EU-Asia traffic vectoring north over Caspian. Pacific/ME routes via Oman (MCT) or Pakistan FIRs to avoid bottlenecks.
            </p>
            <p>
              <strong style="color:var(--accent-green)">🔧 Fleet Status:</strong> No acute faults fleet-wide. Monitor A380s for hydraulic drift (12% risk in 24h). Pre-flight diagnostics scheduled for DXB returnees.
            </p>
          </div>
        </div>
      </div>

      <div class="grid-2">
        <!-- Critical Airport Status -->
        <div class="card">
          <div class="card-header">
            <span class="card-title"><span class="icon">🏢</span> Airport Status</span>
          </div>
          <table class="data-table">
            <thead>
              <tr>
                <th>Airport</th>
                <th>Status</th>
                <th>Delay</th>
                <th>Cancel %</th>
                <th>Disruption</th>
              </tr>
            </thead>
            <tbody>
              ${airports.slice(0, 10).sort((a, b) => b.disruption - a.disruption).map(a => `
                <tr>
                  <td><strong>${a.code}</strong> <span style="color:var(--text-muted)">${a.city}</span></td>
                  <td>${createBadgeHTML(a.status)}</td>
                  <td style="font-family:var(--font-mono)">${a.avgDelay}m</td>
                  <td style="font-family:var(--font-mono)">${a.cancellations}%</td>
                  <td>
                    <div style="display:flex;align-items:center;gap:var(--space-2)">
                      <div class="progress-bar" style="width:60px">
                        <div class="fill ${a.disruption > 3.5 ? 'red' : a.disruption > 2 ? 'yellow' : 'green'}" style="width:${(a.disruption / 5) * 100}%"></div>
                      </div>
                      <span style="font-family:var(--font-mono);font-size:var(--text-xs)">${a.disruption.toFixed(1)}</span>
                    </div>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>

        <!-- Active NOTAMs -->
        <div class="card">
          <div class="card-header">
            <span class="card-title"><span class="icon">📢</span> Active NOTAMs & Alerts</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:var(--space-3)">
            ${activeAlerts.map(n => {
        const sev = n.severity === 'critical' ? 'red' : n.severity === 'warning' ? 'yellow' : 'blue';
        return `
                <div style="padding:var(--space-3);border-radius:var(--radius-sm);background:var(--bg-tertiary);border-left:3px solid var(--accent-${sev})">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:var(--space-1)">
                    <span style="font-size:var(--text-sm);font-weight:600;color:var(--text-primary)">${n.airport} — ${n.title}</span>
                    <span class="badge ${sev}" style="font-size:9px">${n.severity.toUpperCase()}</span>
                  </div>
                  <p style="font-size:var(--text-xs);color:var(--text-secondary)">${n.description}</p>
                </div>
              `;
    }).join('')}
          </div>
        </div>
      </div>
    </div>
  `;

    // Init mini map
    setTimeout(() => {
        if (miniMap) { miniMap.remove(); miniMap = null; }
        miniMap = initMap('overview-map', [25, 55], 2);

        airports.forEach(a => {
            L.marker([a.lat, a.lng], { icon: createAirportIcon(a.status) })
                .addTo(miniMap)
                .bindPopup(createAirportPopup(a), { className: 'aircraft-popup' });
        });
    }, 100);
}
