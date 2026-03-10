// Aircraft Health Module — Powered by ML Backend
import { fetchFleetHealth } from '../utils/api.js';

export function renderHealth(container) {
  container.innerHTML = `
    <div class="animate-slide-up">
      <div class="grid-4" id="health-kpis">
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
      </div>
      <div class="card" style="margin-top:var(--space-4)">
        <div class="card-header">
          <span class="card-title"><span class="icon">🔬</span> ML Fleet Health Analysis</span>
          <span class="badge green" id="health-model-badge">GradientBoosting</span>
        </div>
        <div id="fleet-table" style="max-height:500px;overflow-y:auto">
          <p style="color:var(--text-muted);text-align:center;padding:var(--space-6)">Loading ML predictions...</p>
        </div>
      </div>
      <div id="aircraft-detail" style="margin-top:var(--space-4)"></div>
    </div>
  `;
  loadHealthData();
}

async function loadHealthData() {
  const data = await fetchFleetHealth();
  if (!data) {
    document.getElementById('fleet-table').innerHTML =
      '<p style="color:var(--accent-red);text-align:center;padding:var(--space-6)">⚠ ML backend not reachable (port 5000)</p>';
    return;
  }

  const { fleet, summary, model_info } = data;

  // Update KPIs
  const kpis = document.getElementById('health-kpis');
  if (kpis) {
    kpis.innerHTML = `
      <div class="stat-card green">
        <span class="stat-label">FLEET HEALTH</span>
        <span class="stat-value green">${summary.avg_health}%</span>
        <span class="stat-detail">${summary.total} aircraft</span>
      </div>
      <div class="stat-card cyan">
        <span class="stat-label">HEALTHY</span>
        <span class="stat-value cyan">${summary.healthy}</span>
        <span class="stat-detail">>90% health</span>
      </div>
      <div class="stat-card yellow">
        <span class="stat-label">CAUTION</span>
        <span class="stat-value yellow">${summary.caution}</span>
        <span class="stat-detail">75-90% health</span>
      </div>
      <div class="stat-card ${summary.warning > 0 ? 'red' : 'green'}">
        <span class="stat-label">WARNING</span>
        <span class="stat-value ${summary.warning > 0 ? 'red' : 'green'}">${summary.warning}</span>
        <span class="stat-detail"><75% health</span>
      </div>
    `;
  }

  // Model badge
  const badge = document.getElementById('health-model-badge');
  if (badge && model_info.metrics) {
    badge.textContent = `${model_info.risk_model} · R²=${model_info.metrics.r2_score || 'N/A'}`;
  }

  // Fleet table
  const sorted = [...fleet].sort((a, b) => b.risk_score - a.risk_score);
  const tableEl = document.getElementById('fleet-table');
  if (tableEl) {
    tableEl.innerHTML = `
      <table class="data-table">
        <thead>
          <tr>
            <th>Registration</th>
            <th>Type</th>
            <th>Airline</th>
            <th>Health</th>
            <th>Risk Score</th>
            <th>Fault Prediction</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          ${sorted.map(a => {
      const healthColor = a.overall_health >= 90 ? 'var(--accent-green)' : a.overall_health >= 75 ? 'var(--accent-yellow)' : 'var(--accent-red)';
      const riskColor = a.risk_score >= 50 ? 'var(--accent-red)' : a.risk_score >= 30 ? 'var(--accent-orange)' : a.risk_score >= 15 ? 'var(--accent-yellow)' : 'var(--accent-green)';
      return `
              <tr style="cursor:pointer" onclick="document.dispatchEvent(new CustomEvent('show-aircraft', { detail: ${JSON.stringify(JSON.stringify(a))} }))">
                <td style="font-weight:600;font-family:var(--font-mono)">${a.registration}</td>
                <td style="font-size:var(--text-xs)">${a.aircraft_type}</td>
                <td style="font-size:var(--text-xs)">${a.airline}</td>
                <td>
                  <div style="display:flex;align-items:center;gap:var(--space-2)">
                    <div style="width:50px;height:6px;background:var(--bg-tertiary);border-radius:3px">
                      <div style="width:${a.overall_health}%;height:100%;background:${healthColor};border-radius:3px"></div>
                    </div>
                    <span style="font-size:var(--text-xs);color:${healthColor}">${a.overall_health}%</span>
                  </div>
                </td>
                <td style="color:${riskColor};font-weight:600">${a.risk_score}%</td>
                <td><span class="badge ${a.fault_category === 'None' ? 'green' : a.fault_category === 'Engine' ? 'red' : 'yellow'}">${a.fault_category}</span></td>
                <td style="font-size:10px;max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${a.recommended_action}</td>
              </tr>
            `;
    }).join('')}
        </tbody>
      </table>
    `;
  }

  // Listen for aircraft detail clicks
  document.addEventListener('show-aircraft', (e) => {
    try {
      const aircraft = JSON.parse(e.detail);
      showAircraftDetail(aircraft);
    } catch (err) { /* ignore */ }
  });
}

function showAircraftDetail(a) {
  const detailEl = document.getElementById('aircraft-detail');
  if (!detailEl) return;

  const sysHealth = a.system_health || {};

  detailEl.innerHTML = `
    <div class="card animate-slide-up">
      <div class="card-header">
        <span class="card-title"><span class="icon">🛩️</span> ${a.registration} — ${a.aircraft_type} (${a.airline})</span>
        <span class="badge ${a.risk_label === 'Critical' ? 'red' : a.risk_label === 'High' ? 'orange' : a.risk_label === 'Moderate' ? 'yellow' : 'green'}">${a.risk_label} Risk</span>
      </div>
      <div class="grid-3" style="gap:var(--space-4)">
        <!-- System Health Gauges -->
        <div style="text-align:center">
          <div style="font-size:var(--text-xs);color:var(--text-muted);margin-bottom:var(--space-2)">ENGINE</div>
          ${renderGauge(sysHealth.engine?.health || 0, sysHealth.engine?.status || 'unknown')}
          ${a.sensor_data ? `<div style="font-size:10px;color:var(--text-muted);margin-top:var(--space-1)">
            Temp: ${a.sensor_data.engine_temp}°C · Vib: ${a.sensor_data.vibration} mm/s · Oil: ${a.sensor_data.oil_pressure} PSI
          </div>` : ''}
        </div>
        <div style="text-align:center">
          <div style="font-size:var(--text-xs);color:var(--text-muted);margin-bottom:var(--space-2)">HYDRAULICS</div>
          ${renderGauge(sysHealth.hydraulics?.health || 0, sysHealth.hydraulics?.status || 'unknown')}
          ${a.sensor_data ? `<div style="font-size:10px;color:var(--text-muted);margin-top:var(--space-1)">
            Press: ${a.sensor_data.hydraulic_pressure} PSI · Fluid: ${a.sensor_data.hydraulic_fluid}%
          </div>` : ''}
        </div>
        <div style="text-align:center">
          <div style="font-size:var(--text-xs);color:var(--text-muted);margin-bottom:var(--space-2)">ELECTRICAL</div>
          ${renderGauge(sysHealth.electrical?.health || 0, sysHealth.electrical?.status || 'unknown')}
          ${a.sensor_data ? `<div style="font-size:10px;color:var(--text-muted);margin-top:var(--space-1)">
            Voltage: ${a.sensor_data.voltage}V · Load: ${a.sensor_data.load_pct}%
          </div>` : ''}
        </div>
      </div>

      <!-- Fault Probabilities -->
      <div style="margin-top:var(--space-4)">
        <div style="font-size:var(--text-xs);color:var(--text-muted);margin-bottom:var(--space-2)">ML FAULT PROBABILITIES</div>
        <div style="display:flex;gap:var(--space-3);flex-wrap:wrap">
          ${Object.entries(a.fault_probabilities || {}).map(([cat, pct]) => `
            <div style="padding:var(--space-2) var(--space-3);background:var(--bg-tertiary);border-radius:var(--radius-sm);font-size:var(--text-xs)">
              <span style="color:var(--text-muted)">${cat}:</span>
              <strong style="color:${pct > 30 ? 'var(--accent-red)' : pct > 15 ? 'var(--accent-yellow)' : 'var(--accent-green)'}">${pct}%</strong>
            </div>
          `).join('')}
        </div>
      </div>

      <!-- Predicted Issues -->
      ${a.predicted_issues && a.predicted_issues.length > 0 ? `
        <div style="margin-top:var(--space-4)">
          <div style="font-size:var(--text-xs);color:var(--text-muted);margin-bottom:var(--space-2)">PREDICTED ISSUES</div>
          ${a.predicted_issues.map(issue => `
            <div style="padding:var(--space-2) var(--space-3);background:rgba(249,115,22,0.08);border-left:3px solid var(--accent-orange);border-radius:var(--radius-sm);margin-bottom:var(--space-2)">
              <span style="font-size:var(--text-xs);font-weight:500">${issue.system}: ${issue.issue}</span>
              <span style="font-size:10px;color:var(--text-muted);display:block">Prob: ${issue.probability}% · Timeframe: ${issue.timeframe}</span>
            </div>
          `).join('')}
        </div>
      ` : ''}

      <!-- Recommended Action -->
      <div style="margin-top:var(--space-4);padding:var(--space-3);background:rgba(34,211,238,0.08);border-radius:var(--radius-sm);border:1px solid rgba(34,211,238,0.15)">
        <span style="font-size:var(--text-xs);color:var(--accent-cyan)">📋 Recommended: ${a.recommended_action}</span>
        <span class="badge ${a.action_priority === 'high' ? 'red' : a.action_priority === 'medium' ? 'yellow' : 'green'}" style="margin-left:var(--space-2);font-size:9px">${a.action_priority}</span>
      </div>
    </div>
  `;
}

function renderGauge(value, status) {
  const color = status === 'nominal' ? 'var(--accent-green)' : status === 'monitor' ? 'var(--accent-yellow)' : status === 'caution' ? 'var(--accent-orange)' : 'var(--accent-red)';
  const circumference = 2 * Math.PI * 40;
  const offset = circumference * (1 - value / 100);

  return `
    <svg width="100" height="100" viewBox="0 0 100 100">
      <circle cx="50" cy="50" r="40" fill="none" stroke="var(--bg-tertiary)" stroke-width="8"/>
      <circle cx="50" cy="50" r="40" fill="none" stroke="${color}" stroke-width="8"
              stroke-dasharray="${circumference}" stroke-dashoffset="${offset}"
              transform="rotate(-90 50 50)" stroke-linecap="round"/>
      <text x="50" y="46" text-anchor="middle" fill="${color}" font-size="16" font-weight="700">${value}%</text>
      <text x="50" y="62" text-anchor="middle" fill="var(--text-muted)" font-size="9" text-transform="uppercase">${status}</text>
    </svg>
  `;
}
