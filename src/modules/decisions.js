// Decision Support Module — Powered by ML Backend
import { fetchDecisionInsights } from '../utils/api.js';

export function renderDecisions(container) {
  container.innerHTML = `
    <div class="animate-slide-up">
      <div class="grid-4" id="decision-kpis">
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
        <div class="stat-card"><span class="stat-label">LOADING</span><span class="stat-value">...</span></div>
      </div>
      <div class="card" style="margin-top:var(--space-4)" id="insights-card">
        <div class="card-header">
          <span class="card-title"><span class="icon">💡</span> AI-Generated Insights (ML-Powered)</span>
          <span style="font-size:var(--text-xs);color:var(--text-muted)">Auto-analyzed from ML models</span>
        </div>
        <div id="insights-grid" class="grid-2" style="gap:var(--space-3)">
          <p style="color:var(--text-muted);text-align:center;grid-column:1/-1;padding:var(--space-4)">Loading ML insights...</p>
        </div>
      </div>
      <div class="grid-2" style="margin-top:var(--space-4)">
        <div class="card" id="actions-card">
          <div class="card-header">
            <span class="card-title"><span class="icon">🎯</span> Controller Action Log</span>
          </div>
          <div id="actions-list" style="max-height:400px;overflow-y:auto">
            <p style="color:var(--text-muted);text-align:center;padding:var(--space-4)">Loading...</p>
          </div>
        </div>
        <div class="card" id="report-card">
          <div class="card-header">
            <span class="card-title"><span class="icon">📄</span> Intelligence Report</span>
          </div>
          <div id="report-content" style="padding:var(--space-3)">
            <p style="color:var(--text-muted);text-align:center;padding:var(--space-4)">Loading...</p>
          </div>
        </div>
      </div>
    </div>
  `;
  loadDecisions();
}

async function loadDecisions() {
  const data = await fetchDecisionInsights();
  if (!data) {
    document.getElementById('insights-grid').innerHTML =
      '<p style="color:var(--accent-red);text-align:center;grid-column:1/-1;padding:var(--space-4)">⚠ ML backend not reachable (port 5000)</p>';
    return;
  }

  const { insights, controller_actions, summary, report } = data;

  // KPIs
  const kpis = document.getElementById('decision-kpis');
  if (kpis) {
    kpis.innerHTML = `
      <div class="stat-card red">
        <span class="stat-label">CRITICAL ALERTS</span>
        <span class="stat-value red">${summary.critical}</span>
      </div>
      <div class="stat-card yellow">
        <span class="stat-label">HIGH PRIORITY</span>
        <span class="stat-value yellow">${summary.high}</span>
      </div>
      <div class="stat-card blue">
        <span class="stat-label">ACTIONS PENDING</span>
        <span class="stat-value blue">${summary.actions_pending}</span>
      </div>
      <div class="stat-card green">
        <span class="stat-label">ML MODELS ACTIVE</span>
        <span class="stat-value green">${summary.models_active.length}</span>
        <span class="stat-detail">${summary.models_active.join(', ')}</span>
      </div>
    `;
  }

  // Insights
  const insightGrid = document.getElementById('insights-grid');
  if (insightGrid) {
    insightGrid.innerHTML = insights.map(insight => {
      const borderColor = insight.severity === 'critical' ? 'var(--accent-red)' : insight.severity === 'high' ? 'var(--accent-orange)' : insight.severity === 'medium' ? 'var(--accent-yellow)' : 'var(--accent-green)';
      return `
        <div style="padding:var(--space-4);background:var(--bg-tertiary);border-radius:var(--radius-md);border-left:4px solid ${borderColor}">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:var(--space-2)">
            <span style="font-size:var(--text-sm);font-weight:600">${insight.icon} ${insight.title}</span>
            <span class="badge ${insight.severity === 'critical' ? 'red' : insight.severity === 'high' ? 'orange' : insight.severity === 'medium' ? 'yellow' : 'green'}">${insight.category}</span>
          </div>
          <p style="font-size:var(--text-xs);color:var(--text-secondary);line-height:1.6;margin-bottom:var(--space-2)">${insight.content}</p>
          <div style="display:flex;justify-content:space-between;align-items:center">
            <div style="padding:var(--space-2) var(--space-3);background:rgba(34,211,238,0.08);border-radius:var(--radius-sm);border:1px solid rgba(34,211,238,0.15)">
              <span style="font-size:var(--text-xs);color:var(--accent-cyan)">📋 ${insight.actionable}</span>
            </div>
            <span style="font-size:9px;color:var(--text-muted);font-family:var(--font-mono)">${insight.model}</span>
          </div>
        </div>
      `;
    }).join('');
  }

  // Controller actions
  const actionsEl = document.getElementById('actions-list');
  if (actionsEl) {
    actionsEl.innerHTML = `
      <table class="data-table">
        <thead>
          <tr><th>Time</th><th>Action</th><th>Target</th><th>Source</th><th>Status</th></tr>
        </thead>
        <tbody>
          ${controller_actions.map(a => `
            <tr>
              <td style="font-family:var(--font-mono);font-size:var(--text-xs)">${a.time}</td>
              <td style="font-size:var(--text-xs)">${a.action}</td>
              <td style="font-size:10px;color:var(--text-muted)">${a.target}</td>
              <td><span class="badge blue" style="font-size:9px">${a.source}</span></td>
              <td><span class="badge ${a.status === 'active' ? 'green' : a.status === 'monitoring' ? 'yellow' : 'blue'}">${a.status}</span></td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    `;
  }

  // Report
  const reportEl = document.getElementById('report-content');
  if (reportEl) {
    reportEl.innerHTML = `
      <div style="font-size:var(--text-xs);color:var(--text-secondary);line-height:1.8">
        <div style="margin-bottom:var(--space-3);padding:var(--space-3);background:rgba(34,211,238,0.08);border-radius:var(--radius-sm)">
          <strong style="color:var(--accent-cyan)">Active ML Models:</strong><br>
          ${summary.models_active.map(m => `• ${m}`).join('<br>')}
        </div>
        <strong style="color:var(--text-primary)">Data Sources:</strong> ${report.data_sources.join(', ')}<br>
        <strong style="color:var(--text-primary)">Timestamp:</strong> ${new Date(report.timestamp).toLocaleString()}<br>
        <strong style="color:var(--text-primary)">Next Update:</strong> ${report.next_update}<br>
        <strong style="color:var(--text-primary)">Total Insights:</strong> ${summary.total_insights} (${summary.critical} critical, ${summary.high} high)
      </div>
    `;
  }
}
