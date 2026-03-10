// Congestion Prediction Module — Powered by ML Backend
import { fetchCongestionPredictions } from '../utils/api.js';
import { createChart } from '../utils/chartHelpers.js';

let charts = [];

export function renderCongestion(container) {
  container.innerHTML = `
    <div class="animate-slide-up">
      <div class="grid-4" id="congestion-kpis">
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
      </div>
      <div class="grid-2" style="margin-top:var(--space-4)">
        <div class="card">
          <div class="card-header">
            <span class="card-title"><span class="icon">📊</span> ML Predicted Sector Severity</span>
            <span class="badge green" id="model-badge">RandomForest</span>
          </div>
          <canvas id="severity-chart" height="260"></canvas>
        </div>
        <div class="card">
          <div class="card-header">
            <span class="card-title"><span class="icon">📈</span> ML Severity Forecast (15-120 min)</span>
            <span style="font-size:var(--text-xs);color:var(--text-muted)" id="forecast-conf">Loading...</span>
          </div>
          <canvas id="forecast-chart" height="260"></canvas>
        </div>
      </div>
      <div class="grid-2" style="margin-top:var(--space-4)">
        <div class="card">
          <div class="card-header">
            <span class="card-title"><span class="icon">🛫</span> Sector Load Forecast</span>
          </div>
          <canvas id="load-chart" height="260"></canvas>
        </div>
        <div class="card" id="sector-details-card">
          <div class="card-header">
            <span class="card-title"><span class="icon">🔬</span> ML Model Analysis</span>
          </div>
          <div id="sector-details" style="padding:var(--space-3)">
            <p style="color:var(--text-muted);text-align:center">Loading ML predictions...</p>
          </div>
        </div>
      </div>
    </div>
  `;

  loadPredictions();
}

async function loadPredictions() {
  const data = await fetchCongestionPredictions();
  if (!data) {
    document.getElementById('sector-details').innerHTML =
      '<p style="color:var(--accent-red);text-align:center">⚠ Could not reach ML backend (port 5000)</p>';
    return;
  }

  const { predictions, global_stats, model_info } = data;

  // Update KPIs
  const kpis = document.getElementById('congestion-kpis');
  if (kpis) {
    const critical = global_stats.critical_sectors;
    kpis.innerHTML = `
      <div class="stat-card ${critical > 2 ? 'red' : 'yellow'}">
        <span class="stat-label">CRITICAL SECTORS</span>
        <span class="stat-value ${critical > 2 ? 'red' : 'yellow'}">${critical}</span>
        <span class="stat-detail">of ${global_stats.total_sectors} monitored</span>
      </div>
      <div class="stat-card blue">
        <span class="stat-label">AVG SEVERITY</span>
        <span class="stat-value blue">${global_stats.avg_severity}</span>
        <span class="stat-detail">/5.0 global index</span>
      </div>
      <div class="stat-card green">
        <span class="stat-label">ML CONFIDENCE</span>
        <span class="stat-value green">${Math.round(global_stats.model_confidence * 100)}%</span>
        <span class="stat-detail">R²=${model_info.r2_score}</span>
      </div>
      <div class="stat-card cyan">
        <span class="stat-label">MODEL MAE</span>
        <span class="stat-value cyan">${model_info.mae}</span>
        <span class="stat-detail">${model_info.type}</span>
      </div>
    `;
  }

  // Model badge
  const badge = document.getElementById('model-badge');
  if (badge) badge.textContent = `${model_info.type} · R²=${model_info.r2_score}`;

  // Sort by severity
  const sorted = [...predictions].sort((a, b) => b.severity - a.severity);

  // Severity bar chart
  const sevCtx = document.getElementById('severity-chart');
  if (sevCtx) {
    const colors = sorted.map(p =>
      p.severity >= 4.0 ? 'rgba(239,68,68,0.8)' :
        p.severity >= 3.0 ? 'rgba(249,115,22,0.8)' :
          p.severity >= 2.0 ? 'rgba(234,179,8,0.8)' : 'rgba(34,197,94,0.8)'
    );
    charts.push(createChart(sevCtx, 'bar', {
      labels: sorted.map(p => p.sector_name),
      datasets: [{
        label: 'ML Predicted Severity',
        data: sorted.map(p => p.severity),
        backgroundColor: colors,
        borderRadius: 6
      }]
    }, { plugins: { legend: { display: false } }, scales: { y: { max: 5.5, title: { display: true, text: 'Severity (0-5)' } } } }));
  }

  // Forecast line chart (top 4 sectors)
  const fcastCtx = document.getElementById('forecast-chart');
  if (fcastCtx) {
    const top4 = sorted.slice(0, 4);
    const fcastColors = ['rgba(239,68,68,1)', 'rgba(249,115,22,1)', 'rgba(234,179,8,1)', 'rgba(168,85,247,1)'];
    const datasets = top4.map((p, i) => ({
      label: p.sector_name,
      data: [p.severity, ...p.forecasts.map(f => f.severity)],
      borderColor: fcastColors[i],
      backgroundColor: fcastColors[i].replace('1)', '0.1)'),
      tension: 0.4
    }));
    charts.push(createChart(fcastCtx, 'line', {
      labels: ['Now', '15m', '30m', '60m', '120m'],
      datasets
    }, { scales: { y: { max: 5.5, title: { display: true, text: 'Predicted Severity' } } } }));

    const confEl = document.getElementById('forecast-conf');
    if (confEl) {
      const avgConf = Math.round(top4.reduce((s, p) => s + p.confidence, 0) / top4.length * 100);
      confEl.textContent = `Avg confidence: ${avgConf}%`;
    }
  }

  // Load % chart
  const loadCtx = document.getElementById('load-chart');
  if (loadCtx) {
    const top4 = sorted.slice(0, 4);
    const loadColors = ['rgba(239,68,68,1)', 'rgba(249,115,22,1)', 'rgba(234,179,8,1)', 'rgba(168,85,247,1)'];
    const datasets = top4.map((p, i) => ({
      label: p.sector_name,
      data: [p.load_pct, ...p.forecasts.map(f => f.load_pct)],
      borderColor: loadColors[i],
      borderDash: i > 1 ? [5, 5] : [],
      tension: 0.4
    }));
    charts.push(createChart(loadCtx, 'line', {
      labels: ['Now', '15m', '30m', '60m', '120m'],
      datasets
    }, { scales: { y: { max: 105, title: { display: true, text: 'Capacity %' } } } }));
  }

  // Sector details
  const detailsEl = document.getElementById('sector-details');
  if (detailsEl) {
    detailsEl.innerHTML = `
      <div style="font-size:var(--text-xs);color:var(--text-secondary);line-height:1.8">
        <div style="margin-bottom:var(--space-3);padding:var(--space-2) var(--space-3);background:rgba(34,211,238,0.08);border-radius:var(--radius-sm);border:1px solid rgba(34,211,238,0.15)">
          <strong style="color:var(--accent-cyan)">ML Model:</strong> ${model_info.type}<br>
          <strong style="color:var(--accent-cyan)">Trees:</strong> ${model_info.trees || 'N/A'} · 
          <strong style="color:var(--accent-cyan)">R²:</strong> ${model_info.r2_score} · 
          <strong style="color:var(--accent-cyan)">MAE:</strong> ${model_info.mae}
        </div>
        ${sorted.map(p => {
      const color = p.severity >= 4 ? 'var(--accent-red)' : p.severity >= 3 ? 'var(--accent-orange)' : p.severity >= 2 ? 'var(--accent-yellow)' : 'var(--accent-green)';
      return `
            <div style="display:flex;justify-content:space-between;align-items:center;padding:var(--space-2) 0;border-bottom:1px solid var(--border-color)">
              <span><span style="color:${color};font-weight:600">●</span> ${p.sector_name}</span>
              <div style="display:flex;gap:var(--space-3);align-items:center">
                <span>Severity: <strong style="color:${color}">${p.severity}</strong></span>
                <span>Conf: ${Math.round(p.confidence * 100)}%</span>
                <span class="badge ${p.severity >= 3.5 ? 'red' : p.severity >= 2.5 ? 'yellow' : 'green'}">${p.severity_label}</span>
              </div>
            </div>`;
    }).join('')}
      </div>
    `;
  }
}
