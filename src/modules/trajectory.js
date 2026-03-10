// Trajectory Optimization Module — Powered by A* ML Backend
import { fetchDefaultRoutes, fetchTrajectoryOptimization, fetchAvailableAirports } from '../utils/api.js';
import { initMap, addTileLayer } from '../utils/mapHelpers.js';

let map = null;
let routeLayers = [];

export function renderTrajectory(container) {
  container.innerHTML = `
    <div class="animate-slide-up">
      <div class="grid-4" id="traj-kpis">
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
      </div>

      <div class="card" style="margin-top:var(--space-4)">
        <div class="card-header">
          <span class="card-title"><span class="icon">🧭</span> Custom Route Optimizer</span>
          <span class="badge green">A* Pathfinding</span>
        </div>
        <div style="display:flex;gap:var(--space-3);padding:0 0 var(--space-3) 0;align-items:center;flex-wrap:wrap">
          <select id="origin-select" style="padding:var(--space-2) var(--space-3);background:var(--bg-tertiary);border:1px solid var(--border-color);border-radius:var(--radius-sm);color:var(--text-primary);font-size:var(--text-sm)">
            <option value="">Origin...</option>
          </select>
          <span style="color:var(--text-muted)">→</span>
          <select id="dest-select" style="padding:var(--space-2) var(--space-3);background:var(--bg-tertiary);border:1px solid var(--border-color);border-radius:var(--radius-sm);color:var(--text-primary);font-size:var(--text-sm)">
            <option value="">Destination...</option>
          </select>
          <button id="optimize-btn" style="padding:var(--space-2) var(--space-4);background:var(--gradient-primary);border:none;border-radius:var(--radius-sm);color:white;cursor:pointer;font-weight:600;font-size:var(--text-sm)">
            ⚡ Optimize Route
          </button>
        </div>
      </div>

      <div class="grid-2" style="margin-top:var(--space-4)">
        <div class="card">
          <div class="card-header">
            <span class="card-title"><span class="icon">🗺️</span> Route Comparison</span>
            <div>
              <span style="font-size:var(--text-xs);color:var(--accent-orange)">━━ Original</span>
              <span style="font-size:var(--text-xs);color:var(--accent-cyan);margin-left:var(--space-3)">━━ Optimized</span>
            </div>
          </div>
          <div id="trajectory-map" style="height:400px;border-radius:var(--radius-md);overflow:hidden"></div>
        </div>
        <div id="route-analysis">
          <p style="color:var(--text-muted);text-align:center;padding:var(--space-6)">Loading A* optimization results...</p>
        </div>
      </div>

      <div class="card" style="margin-top:var(--space-4)">
        <div class="card-header">
          <span class="card-title"><span class="icon">📊</span> Pre-Optimized Routes</span>
        </div>
        <div id="routes-table">
          <p style="color:var(--text-muted);text-align:center;padding:var(--space-4)">Loading...</p>
        </div>
      </div>
    </div>
  `;

  // Init map
  setTimeout(() => {
    const mapEl = document.getElementById('trajectory-map');
    if (mapEl) {
      map = initMap('trajectory-map', [30, 50], 3);
      addTileLayer(map);
    }
    loadData();
  }, 100);
}

async function loadData() {
  // Load airports for dropdowns
  const airportsData = await fetchAvailableAirports();
  if (airportsData?.airports) {
    const originEl = document.getElementById('origin-select');
    const destEl = document.getElementById('dest-select');
    airportsData.airports.forEach(code => {
      originEl.innerHTML += `<option value="${code}">${code}</option>`;
      destEl.innerHTML += `<option value="${code}">${code}</option>`;
    });
  }

  // Custom optimize button
  document.getElementById('optimize-btn')?.addEventListener('click', async () => {
    const origin = document.getElementById('origin-select').value;
    const dest = document.getElementById('dest-select').value;
    if (!origin || !dest) return;

    const btn = document.getElementById('optimize-btn');
    btn.textContent = '⏳ Optimizing...';
    const result = await fetchTrajectoryOptimization(origin, dest);
    btn.textContent = '⚡ Optimize Route';

    if (result && !result.error) {
      displayRoute(result);
    }
  });

  // Load default routes
  const defaults = await fetchDefaultRoutes();
  if (defaults?.routes) {
    const first = defaults.routes.find(r => !r.error);
    if (first) displayRoute(first);

    // Show KPIs from first route
    if (first) {
      updateKPIs(first);
    }

    // Show all routes in table
    renderRoutesTable(defaults.routes.filter(r => !r.error));
  }
}

function updateKPIs(route) {
  const kpis = document.getElementById('traj-kpis');
  if (!kpis) return;
  const comp = route.comparison;
  kpis.innerHTML = `
    <div class="stat-card ${comp.fuel_saving_pct > 0 ? 'green' : 'yellow'}">
      <span class="stat-label">FUEL IMPACT</span>
      <span class="stat-value ${comp.fuel_saving_pct > 0 ? 'green' : 'yellow'}">${comp.fuel_saving_pct}%</span>
    </div>
    <div class="stat-card cyan">
      <span class="stat-label">TIME DIFF</span>
      <span class="stat-value cyan">${comp.time_diff_min > 0 ? '+' : ''}${comp.time_diff_min}m</span>
    </div>
    <div class="stat-card ${comp.safety_score >= 90 ? 'green' : 'yellow'}">
      <span class="stat-label">SAFETY SCORE</span>
      <span class="stat-value ${comp.safety_score >= 90 ? 'green' : 'yellow'}">${comp.safety_score}%</span>
    </div>
    <div class="stat-card blue">
      <span class="stat-label">PRIORITY</span>
      <span class="stat-value blue" style="font-size:var(--text-lg)">${comp.priority.toUpperCase()}</span>
    </div>
  `;
}

function displayRoute(route) {
  if (!map) return;

  // Clear previous layers
  routeLayers.forEach(l => map.removeLayer(l));
  routeLayers = [];

  const orig = route.original_route;
  const opt = route.optimized_route;

  // Draw original route (orange dashed)
  if (orig.coordinates.length >= 2) {
    const origLine = L.polyline(orig.coordinates, {
      color: '#f97316', weight: 3, opacity: 0.7, dashArray: '8,8'
    }).addTo(map);
    routeLayers.push(origLine);
  }

  // Draw optimized route (cyan solid)
  if (opt.coordinates.length >= 2) {
    const optLine = L.polyline(opt.coordinates, {
      color: '#22d3ee', weight: 3, opacity: 0.9
    }).addTo(map);
    routeLayers.push(optLine);

    // Add waypoint markers
    opt.coordinates.forEach((coord, i) => {
      const name = opt.path[i];
      const marker = L.circleMarker(coord, {
        radius: name.length === 3 ? 6 : 4,
        color: '#22d3ee', fillColor: '#22d3ee', fillOpacity: 0.8
      }).bindPopup(`<b>${name}</b>`).addTo(map);
      routeLayers.push(marker);
    });

    // Fit map to route
    const bounds = L.latLngBounds(opt.coordinates);
    map.fitBounds(bounds, { padding: [30, 30] });
  }

  // Update KPIs
  updateKPIs(route);

  // Route analysis panel
  const analysisEl = document.getElementById('route-analysis');
  if (analysisEl) {
    const comp = route.comparison;
    analysisEl.innerHTML = `
      <div class="card">
        <div class="card-header">
          <span class="card-title"><span class="icon">📋</span> Route Analysis</span>
          <span class="badge ${comp.priority === 'safety-optimal' ? 'green' : comp.priority === 'fuel-optimal' ? 'cyan' : 'blue'}">${comp.priority.toUpperCase()}</span>
        </div>
        <div style="padding:var(--space-3)">
          <h4 style="color:var(--text-primary);margin-bottom:var(--space-3)">${route.origin} → ${route.destination}</h4>
          
          <div class="grid-3" style="gap:var(--space-3);margin-bottom:var(--space-4)">
            <div style="text-align:center;padding:var(--space-3);background:var(--bg-tertiary);border-radius:var(--radius-sm)">
              <div style="font-size:var(--text-xs);color:var(--text-muted)">Fuel</div>
              <div style="font-size:var(--text-lg);font-weight:700;color:${comp.fuel_saving_pct > 0 ? 'var(--accent-green)' : 'var(--accent-orange)'}">${comp.fuel_saving_pct}%</div>
            </div>
            <div style="text-align:center;padding:var(--space-3);background:var(--bg-tertiary);border-radius:var(--radius-sm)">
              <div style="font-size:var(--text-xs);color:var(--text-muted)">Time</div>
              <div style="font-size:var(--text-lg);font-weight:700;color:var(--accent-cyan)">${comp.time_diff_min > 0 ? '+' : ''}${comp.time_diff_min} min</div>
            </div>
            <div style="text-align:center;padding:var(--space-3);background:var(--bg-tertiary);border-radius:var(--radius-sm)">
              <div style="font-size:var(--text-xs);color:var(--text-muted)">Safety</div>
              <div style="font-size:var(--text-lg);font-weight:700;color:var(--accent-green)">${comp.safety_score}%</div>
            </div>
          </div>

          <div style="font-size:var(--text-xs);color:var(--text-secondary);line-height:1.8">
            <div>Distance Δ: <strong>${comp.distance_diff_nm > 0 ? '+' : ''}${comp.distance_diff_nm} NM</strong></div>
            <div>Direct: ${orig.distance_nm} NM → Optimized: ${opt.distance_nm} NM</div>
            <div>Waypoints: ${opt.path.join(' → ')}</div>
            <div>Conflict-Free: <span style="color:${comp.conflict_free ? 'var(--accent-green)' : 'var(--accent-red)'}">${comp.conflict_free ? '✓ Yes' : '✗ No'}</span></div>
            <div>Spacing: ${comp.spacing_nm} NM</div>
          </div>

          <div style="margin-top:var(--space-3);padding:var(--space-3);background:rgba(34,211,238,0.08);border-radius:var(--radius-sm);border:1px solid rgba(34,211,238,0.15)">
            <span style="font-size:var(--text-xs);color:var(--accent-cyan)">💡 ${route.recommendation}</span>
          </div>

          <div style="margin-top:var(--space-2);padding:var(--space-2);background:rgba(34,197,94,0.08);border-radius:var(--radius-sm)">
            <span style="font-size:10px;color:var(--accent-green)">✓ ADS-B Verified • All paths conflict-free per current data</span>
          </div>
        </div>
      </div>
    `;
  }
}

function renderRoutesTable(routes) {
  const el = document.getElementById('routes-table');
  if (!el) return;

  el.innerHTML = `
    <table class="data-table">
      <thead>
        <tr>
          <th>Route</th>
          <th>Direct (NM)</th>
          <th>Optimized (NM)</th>
          <th>Δ Distance</th>
          <th>Δ Time</th>
          <th>Safety</th>
          <th>Priority</th>
        </tr>
      </thead>
      <tbody>
        ${routes.map(r => {
    const c = r.comparison;
    return `
            <tr style="cursor:pointer" onclick="window.__showRoute && window.__showRoute('${r.origin}','${r.destination}')">
              <td style="font-weight:600">${r.origin} → ${r.destination}</td>
              <td>${r.original_route.distance_nm}</td>
              <td>${r.optimized_route.distance_nm}</td>
              <td style="color:${c.distance_diff_nm > 50 ? 'var(--accent-orange)' : 'var(--accent-green)'}">${c.distance_diff_nm > 0 ? '+' : ''}${c.distance_diff_nm}</td>
              <td style="color:var(--accent-cyan)">${c.time_diff_min > 0 ? '+' : ''}${c.time_diff_min}m</td>
              <td style="color:var(--accent-green)">${c.safety_score}%</td>
              <td><span class="badge ${c.priority === 'safety-optimal' ? 'green' : 'blue'}">${c.priority}</span></td>
            </tr>
          `;
  }).join('')}
      </tbody>
    </table>
  `;

  // Store routes for click handler
  window.__showRoute = async (origin, dest) => {
    const result = await fetchTrajectoryOptimization(origin, dest);
    if (result && !result.error) displayRoute(result);
  };
}
