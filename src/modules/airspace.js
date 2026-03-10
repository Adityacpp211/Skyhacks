// Airspace Intelligence Module
import { restrictedZones, notams, getZoneTypeColor, getZoneBorderColor } from '../data/airspace.js';
import { weatherZones, getWeatherTypeIcon, getWeatherSeverityColor } from '../data/weather.js';
import { airports } from '../data/airports.js';
import { createBadgeHTML } from '../utils/formatters.js';
import { initMap, createAirportIcon } from '../utils/mapHelpers.js';
import L from 'leaflet';

let airspaceMap = null;

export function renderAirspace(container) {
    container.innerHTML = `
    <div class="animate-slide-up">
      <!-- Risk summary cards -->
      <div class="grid-4" style="margin-bottom:var(--space-4)">
        <div class="stat-card red">
          <span class="stat-label">Active Restrictions</span>
          <span class="stat-value red">${restrictedZones.filter(z => z.active).length}</span>
          <span class="stat-change up">Conflict zones active</span>
        </div>
        <div class="stat-card yellow">
          <span class="stat-label">Weather Advisories</span>
          <span class="stat-value yellow">${weatherZones.filter(w => w.active).length}</span>
          <span class="stat-change neutral">Blizzard · Dust · Storm</span>
        </div>
        <div class="stat-card orange" style="--accent-orange: #f97316">
          <span class="stat-label">Active NOTAMs</span>
          <span class="stat-value" style="color:#f97316">${notams.filter(n => n.active).length}</span>
          <span class="stat-change up">${notams.filter(n => n.severity === 'critical').length} critical</span>
        </div>
        <div class="stat-card purple">
          <span class="stat-label">Risk Level</span>
          <span class="stat-value purple">HIGH</span>
          <span class="stat-change up">Middle East · E. Asia</span>
        </div>
      </div>

      <!-- Map with overlays -->
      <div class="card" style="padding:0;overflow:hidden;margin-bottom:var(--space-4)">
        <div class="card-header" style="padding:var(--space-3) var(--space-5)">
          <span class="card-title"><span class="icon">🛡️</span> Global Risk Map</span>
          <div style="display:flex;gap:var(--space-2)">
            <span class="badge red">Restricted Zones</span>
            <span class="badge yellow">Weather</span>
            <span class="badge blue">NOTAMs</span>
          </div>
        </div>
        <div id="airspace-map" class="map-container full" style="border-radius:0;border:none;height:420px"></div>
      </div>

      <div class="grid-2">
        <!-- Restricted Zones -->
        <div class="card">
          <div class="card-header">
            <span class="card-title"><span class="icon">🚫</span> Restricted & Conflict Zones</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:var(--space-3)">
            ${restrictedZones.map(z => `
              <div style="padding:var(--space-3);background:var(--bg-tertiary);border-radius:var(--radius-sm);border-left:3px solid ${getZoneBorderColor(z.type)}">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:var(--space-1)">
                  <span style="font-weight:600;font-size:var(--text-sm)">${z.name}</span>
                  <span class="badge ${z.severity >= 4 ? 'red' : 'orange'}">${z.type.toUpperCase()}</span>
                </div>
                <p style="font-size:var(--text-xs);color:var(--text-secondary);margin-bottom:var(--space-2)">${z.description}</p>
                <p style="font-size:var(--text-xs);color:var(--accent-cyan)">📡 ${z.advisory}</p>
              </div>
            `).join('')}
          </div>
        </div>

        <!-- Weather & NOTAMs -->
        <div style="display:flex;flex-direction:column;gap:var(--space-4)">
          <div class="card">
            <div class="card-header">
              <span class="card-title"><span class="icon">🌦️</span> Weather Advisories</span>
            </div>
            <div style="display:flex;flex-direction:column;gap:var(--space-3)">
              ${weatherZones.map(w => `
                <div style="padding:var(--space-3);background:var(--bg-tertiary);border-radius:var(--radius-sm);display:flex;gap:var(--space-3);align-items:flex-start">
                  <span style="font-size:24px">${getWeatherTypeIcon(w.type)}</span>
                  <div style="flex:1">
                    <div style="font-weight:600;font-size:var(--text-sm);margin-bottom:2px">${w.name}</div>
                    <div style="font-size:var(--text-xs);color:var(--text-secondary)">${w.description}</div>
                    <div style="font-size:var(--text-xs);color:var(--text-muted);margin-top:4px">
                      Wind: ${w.windSpeed}kts · Vis: ${w.visibility}mi · Severity: ${w.severity}/5
                    </div>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>

          <div class="card">
            <div class="card-header">
              <span class="card-title"><span class="icon">📋</span> NOTAMs Summary</span>
            </div>
            <div style="display:flex;flex-direction:column;gap:var(--space-2)">
              ${notams.map(n => {
        const color = n.severity === 'critical' ? 'red' : n.severity === 'warning' ? 'yellow' : 'blue';
        return `
                  <div style="display:flex;gap:var(--space-3);padding:var(--space-2) 0;border-bottom:1px solid var(--border-secondary);align-items:center">
                    <span class="badge ${color}" style="min-width:55px;justify-content:center;font-size:9px">${n.severity.toUpperCase()}</span>
                    <div style="flex:1">
                      <span style="font-size:var(--text-sm);font-weight:500">${n.airport}</span>
                      <span style="font-size:var(--text-xs);color:var(--text-muted)"> — ${n.title}</span>
                    </div>
                  </div>
                `;
    }).join('')}
            </div>
          </div>
        </div>
      </div>
    </div>
  `;

    // Init airspace map
    setTimeout(() => {
        if (airspaceMap) { airspaceMap.remove(); airspaceMap = null; }
        airspaceMap = initMap('airspace-map', [28, 50], 3);

        // Add airports
        airports.forEach(a => {
            L.marker([a.lat, a.lng], { icon: createAirportIcon(a.status) })
                .addTo(airspaceMap)
                .bindTooltip(a.code, { permanent: true, direction: 'top', className: 'airport-label', offset: [0, -8] });
        });

        // Add restricted zones
        restrictedZones.forEach(z => {
            if (z.polygon && z.polygon.length > 0) {
                L.polygon(z.polygon, {
                    color: getZoneBorderColor(z.type),
                    fillColor: getZoneTypeColor(z.type),
                    fillOpacity: 0.3,
                    weight: 2,
                    dashArray: '5,5'
                }).addTo(airspaceMap)
                    .bindPopup(`<div class="popup-content"><div class="popup-callsign">${z.name}</div><div style="font-size:12px;color:#8b95b0">${z.description}</div><div style="font-size:11px;color:#22d3ee;margin-top:6px">${z.advisory}</div></div>`, { className: 'aircraft-popup' });
            }
        });

        // Add weather zones
        weatherZones.forEach(w => {
            if (w.polygon && w.polygon.length > 0) {
                L.polygon(w.polygon, {
                    color: getWeatherSeverityColor(w.severity),
                    fillColor: getWeatherSeverityColor(w.severity),
                    fillOpacity: 0.15,
                    weight: 1.5
                }).addTo(airspaceMap)
                    .bindPopup(`<div class="popup-content"><div class="popup-callsign">${getWeatherTypeIcon(w.type)} ${w.name}</div><div style="font-size:12px;color:#8b95b0">${w.description}</div></div>`, { className: 'aircraft-popup' });
            }
        });
    }, 100);
}
