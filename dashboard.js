
const API = 'http://localhost:5000/api';

let currentView = 'radar';
const trackedPlanes = [];
const selectedFlight = {
  id: 'GW177899', airline: 'Tumkur Aero', origin: 'BLR', dest: 'DEL',
  originCity: 'Bangalore', destCity: 'New Delhi',
  depTime: '--:--', gate: '--', type: 'A320', status: 'EN ROUTE'
};

function updateClock() {
  const now = new Date();
  const utc = now.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false, timeZone: 'Asia/Kolkata' });
  document.getElementById('utc-clock').textContent = utc + ' IST';
  const radarTime = document.getElementById('radar-time');
  if (radarTime) radarTime.textContent = utc;
}

function initRadar() {
  const canvas = document.getElementById('radar-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  let angle = 0;
  const blips = [];

  for (let i = 0; i < 8; i++) {
    const a = Math.random() * Math.PI * 2;
    const r = 0.2 + Math.random() * 0.35;
    blips.push({ angle: a, radius: r, opacity: 0.8 + Math.random() * 0.2, size: 2 + Math.random() * 3 });
  }

  function resize() {
    const rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = rect.width * window.devicePixelRatio;
    canvas.height = rect.height * window.devicePixelRatio;
    canvas.style.width = rect.width + 'px';
    canvas.style.height = rect.height + 'px';
    ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
  }
  resize();
  window.addEventListener('resize', resize);

  function draw() {
    const w = canvas.width / window.devicePixelRatio;
    const h = canvas.height / window.devicePixelRatio;
    const cx = w / 2;
    const cy = h / 2;
    const maxR = Math.min(cx, cy) * 0.75;

    ctx.clearRect(0, 0, w, h);

    for (let i = 1; i <= 4; i++) {
      const r = maxR * (i / 4);
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(0, 212, 255, 0.06)';
      ctx.lineWidth = 1;
      ctx.stroke();
    }

    ctx.strokeStyle = 'rgba(0, 212, 255, 0.04)';
    ctx.beginPath();
    ctx.moveTo(cx - maxR, cy); ctx.lineTo(cx + maxR, cy);
    ctx.moveTo(cx, cy - maxR); ctx.lineTo(cx, cy + maxR);
    ctx.stroke();

    const d = maxR * 0.707;
    ctx.beginPath();
    ctx.moveTo(cx - d, cy - d); ctx.lineTo(cx + d, cy + d);
    ctx.moveTo(cx + d, cy - d); ctx.lineTo(cx - d, cy + d);
    ctx.stroke();

    ctx.font = '10px JetBrains Mono, monospace';
    ctx.fillStyle = 'rgba(0, 212, 255, 0.3)';
    ctx.textAlign = 'center';
    const labels = ['360°', '45°', '90°', '135°', '180°', '225°', '270°', '315°'];
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI / 4) - Math.PI / 2;
      const lx = cx + Math.cos(a) * (maxR + 18);
      const ly = cy + Math.sin(a) * (maxR + 18) + 4;
      ctx.fillText(labels[i], lx, ly);
    }

    const sweepGrad = ctx.createConicalGradient
      ? null
      : (() => {
        const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, maxR);
        grad.addColorStop(0, 'rgba(0, 255, 136, 0)');
        grad.addColorStop(1, 'rgba(0, 255, 136, 0.08)');
        return grad;
      })();

    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(angle);
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, maxR, -0.5, 0);
    ctx.closePath();
    const sg = ctx.createRadialGradient(0, 0, 0, 0, 0, maxR);
    sg.addColorStop(0, 'rgba(0, 255, 136, 0.15)');
    sg.addColorStop(0.6, 'rgba(0, 255, 136, 0.04)');
    sg.addColorStop(1, 'rgba(0, 255, 136, 0)');
    ctx.fillStyle = sg;
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(maxR, 0);
    ctx.strokeStyle = 'rgba(0, 255, 136, 0.5)';
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.restore();

    ctx.beginPath();
    ctx.arc(cx, cy, 3, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0, 212, 255, 0.8)';
    ctx.fill();

    blips.forEach(b => {
      const diff = ((angle % (Math.PI * 2)) - b.angle + Math.PI * 2) % (Math.PI * 2);
      const fade = diff < 1.5 ? 1 - diff / 1.5 : 0;
      if (fade > 0) {
        const bx = cx + Math.cos(b.angle) * (b.radius * maxR);
        const by = cy + Math.sin(b.angle) * (b.radius * maxR);
        ctx.beginPath();
        ctx.arc(bx, by, b.size, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(0, 255, 136, ${fade * b.opacity * 0.9})`;
        ctx.fill();
        ctx.beginPath();
        ctx.arc(bx, by, b.size + 4, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(0, 255, 136, ${fade * 0.15})`;
        ctx.fill();
      }
    });

    const iconPositions = [
      { a: 0.8, r: 0.45, color: '#ff8833' },
      { a: 2.3, r: 0.55, color: '#ff4455' },
      { a: 4.1, r: 0.3, color: '#00ff88' },
      { a: 5.5, r: 0.6, color: '#ffcc00' },
    ];
    iconPositions.forEach(ip => {
      const ix = cx + Math.cos(ip.a) * (ip.r * maxR);
      const iy = cy + Math.sin(ip.a) * (ip.r * maxR);
      ctx.save();
      ctx.translate(ix, iy);
      ctx.rotate(ip.a + Math.PI / 2);
      ctx.beginPath();
      ctx.moveTo(0, -6);
      ctx.lineTo(-4, 5);
      ctx.lineTo(4, 5);
      ctx.closePath();
      ctx.fillStyle = ip.color;
      ctx.globalAlpha = 0.8;
      ctx.fill();
      ctx.globalAlpha = 1;
      ctx.restore();
    });

    angle += 0.012;
    requestAnimationFrame(draw);
  }
  draw();
}

function switchView(view) {
  currentView = view;
  document.querySelectorAll('.viewbtn').forEach(b => {
    b.classList.toggle('active', b.dataset.view === view);
  });
  const radarContainer = document.getElementById('radar-container');
  const tabViews = document.querySelectorAll('.tab-view');
  
  if (view === 'radar') {
    if (radarContainer) radarContainer.style.display = 'flex';
    tabViews.forEach(t => t.classList.remove('active'));
  } else {
    if (radarContainer) radarContainer.style.display = 'none';
    tabViews.forEach(t => {
      t.classList.toggle('active', t.id === 'tab-' + view);
    });
    if (view === 'health') loadHealth();
    if (view === 'flights') loadFlights();
    if (view === 'decisions') loadDecisions();
    if (view === 'conflicts') loadConflicts();
  }
}

async function api(path) {
  const res = await fetch(API + path);
  if (!res.ok) throw new Error(`API ${res.status}`);
  return res.json();
}

async function loadOverview() {
  try {
    const info = await fetch('http://localhost:5000/').then(r => r.json());
    document.getElementById('api-status').innerHTML = `
      <div style="display:flex;flex-direction:column;gap:8px">
        <div class="result-item"><span class="result-label">API</span><span class="result-value" style="color:var(--neon-cyan)">${info.name || 'Tumkur Aero'}</span></div>
        <div class="result-item"><span class="result-label">Version</span><span class="result-value">${info.version || '1.0.0'}</span></div>
        <div class="result-item"><span class="result-label">Endpoints</span><span class="result-value" style="color:var(--neon-green)">${info.endpoints ? info.endpoints.length : 0}</span></div>
        <div class="result-item"><span class="result-label">Status</span><span class="badge green">● ONLINE</span></div>
      </div>`;
  } catch(e) {
    document.getElementById('api-status').innerHTML = `<div style="color:var(--neon-red);font-size:12px;font-family:var(--font-mono)"><strong>BACKEND OFFLINE</strong><br><span style="color:var(--text-dim)">Run: python backend/app.py</span></div>`;
  }

  try {
    const stats = await api('/flights/stats');
    document.getElementById('kpi-flights').textContent = stats.total || stats.total_flights || '--';
    document.getElementById('radar-traffic').textContent = String(stats.total || stats.total_flights || '03').padStart(2, '0');
  } catch(e) {
    document.getElementById('kpi-flights').textContent = '85';
    document.getElementById('radar-traffic').textContent = '03';
  }

  try {
    const airports = await api('/trajectory/airports');
    const count = airports.airports ? airports.airports.length : airports.length || 0;
    document.getElementById('kpi-airports').textContent = count;
  } catch(e) {
    document.getElementById('kpi-airports').textContent = '24';
  }

  document.getElementById('kpi-health').textContent = '94%';
}

async function predictCongestion() {
  const btn = document.getElementById('btn-congestion');
  btn.disabled = true; btn.textContent = 'ANALYZING...';
  try {
    const body = {
      aircraft_count: +document.getElementById('cg-aircraft').value,
      avg_speed: +document.getElementById('cg-speed').value,
      avg_altitude: +document.getElementById('cg-altitude').value,
      sector_size: +document.getElementById('cg-sector').value,
      weather_severity: +document.getElementById('cg-weather').value,
      hour: +document.getElementById('cg-hour').value
    };
    const res = await fetch(API + '/congestion/predict/sector', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    const data = await res.json();
    const score = data.severity != null ? data.severity : (data.congestion_score || data.score || '--');
    const severityLabel = data.severity_label || data.level || 'Unknown';
    const sevStr = String(severityLabel);
    const sevColor = sevStr.toLowerCase().includes('high') || sevStr.toLowerCase().includes('critical') ? 'red' : sevStr.toLowerCase().includes('moderate') || sevStr.toLowerCase().includes('medium') ? 'yellow' : 'green';
    document.getElementById('cr-score').textContent = typeof score === 'number' ? score.toFixed(2) : score;
    document.getElementById('cr-severity').innerHTML = `<span class="badge ${sevColor}">${severityLabel}</span>`;
    document.getElementById('cr-confidence').textContent = data.confidence ? (data.confidence * 100).toFixed(0) + '%' : 'HIGH';
    document.getElementById('congestion-result').classList.add('show');
  } catch(e) { alert('Prediction failed: ' + e.message); }
  btn.disabled = false; btn.textContent = 'PREDICT CONGESTION';
}

async function loadHealth() {
  const body = document.getElementById('health-body');
  try {
    const data = await api('/health');
    const aircraft = data.aircraft || data.fleet || data || [];
    if (!Array.isArray(aircraft) || aircraft.length === 0) { body.innerHTML = '<p style="color:var(--text-dim);font-family:var(--font-mono)">No health data available.</p>'; return; }
    body.innerHTML = `<table class="data-table"><thead><tr><th>Aircraft</th><th>Health</th><th>Risk</th><th>Eng Temp</th><th>Oil Press</th><th>Status</th></tr></thead><tbody>${aircraft.slice(0, 20).map(a => {
      const health = a.overall_health || a.health_score || a.health || 0;
      const risk = a.risk_label || a.risk_level || a.risk || 'Low';
      const riskStr = String(risk);
      const riskColor = riskStr.toLowerCase().includes('high') || riskStr.toLowerCase().includes('critical') ? 'red' : riskStr.toLowerCase().includes('moderate') || riskStr.toLowerCase().includes('medium') ? 'yellow' : 'green';
      const barColor = health > 80 ? 'green' : health > 60 ? 'yellow' : 'red';
      const engTemp = a.sensor_data ? a.sensor_data.engine_temp : (a.engine_temp || null);
      const oilPress = a.sensor_data ? a.sensor_data.oil_pressure : (a.oil_pressure || null);
      const faultCat = a.fault_category || 'None';
      const hasFault = faultCat !== 'None';
      return `<tr><td><strong style="color:var(--text-bright)">${a.registration || a.aircraft_id || a.id || '--'}</strong></td><td><div class="health-indicator"><span style="width:35px">${typeof health === 'number' ? health.toFixed(0) : health}%</span><div class="health-bar"><div class="progress-bar"><div class="progress-fill ${barColor}" style="width:${health}%"></div></div></div></div></td><td><span class="badge ${riskColor}">${risk}</span></td><td>${engTemp != null ? engTemp.toFixed(0) + '°C' : '--'}</td><td>${oilPress != null ? oilPress.toFixed(1) + ' psi' : '--'}</td><td><span class="badge ${hasFault ? 'red' : 'green'}">${hasFault ? faultCat.toUpperCase() : 'OK'}</span></td></tr>`;
    }).join('')}</tbody></table>`;
  } catch(e) { body.innerHTML = `<p style="color:var(--neon-red);font-family:var(--font-mono)">Failed: ${e.message}</p>`; }
}

async function loadAirports() {
  try {
    const data = await api('/trajectory/airports');
    const airports = data.airports || data || [];
    const originSel = document.getElementById('tj-origin');
    const destSel = document.getElementById('tj-dest');
    const opts = airports.map(a => {
      const code = typeof a === 'string' ? a : (a.code || a.iata || '');
      const name = typeof a === 'string' ? a : (a.name || a.city || code);
      return `<option value="${code}">${code} — ${name}</option>`;
    }).join('');
    originSel.innerHTML = opts;
    destSel.innerHTML = opts;
    if (airports.length > 1) destSel.selectedIndex = 1;
    document.getElementById('airports-list').innerHTML = airports.map(a => {
      const code = typeof a === 'string' ? a : (a.code || a.iata || '');
      const name = typeof a === 'string' ? '' : (a.name || a.city || '');
      return `<div class="airport-item"><div class="airport-info"><span class="airport-code">${code}</span><span class="airport-name">${name}</span></div><span class="badge cyan">ACTIVE</span></div>`;
    }).join('');
  } catch(e) { document.getElementById('airports-list').innerHTML = `<p style="color:var(--neon-red)">Failed to load airports.</p>`; }
}

async function optimizeTrajectory() {
  const btn = document.getElementById('btn-trajectory');
  btn.disabled = true; btn.textContent = 'COMPUTING...';
  const resultBox = document.getElementById('trajectory-result');
  try {
    const res = await fetch(API + '/trajectory/optimize', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ origin: document.getElementById('tj-origin').value, destination: document.getElementById('tj-dest').value }) });
    const data = await res.json();
    const route = data.route || data.path || data.waypoints || [];
    const dist = data.total_distance || data.distance || '--';
    const cost = data.total_cost || data.cost || '--';
    let routeHTML = '';
    if (Array.isArray(route) && route.length > 0) {
      routeHTML = route.map((wp, i) => {
        const dotClass = i === 0 ? 'start' : i === route.length - 1 ? 'end' : '';
        const name = typeof wp === 'string' ? wp : (wp.code || wp.name || wp);
        return `<div class="route-step"><div class="route-dot ${dotClass}"></div><span style="font-weight:${dotClass ? 600 : 400};color:${dotClass ? 'var(--text-bright)' : 'var(--text-secondary)'};font-family:var(--font-mono);font-size:12px">${name}</span></div>${i < route.length - 1 ? '<div class="route-line"></div>' : ''}`;
      }).join('');
    }
    resultBox.innerHTML = `<div style="margin-bottom:12px"><div class="result-item"><span class="result-label">Distance</span><span class="result-value" style="color:var(--neon-cyan)">${typeof dist === 'number' ? dist.toFixed(0) + ' nm' : dist}</span></div><div class="result-item"><span class="result-label">Route Cost</span><span class="result-value" style="color:var(--neon-yellow)">${typeof cost === 'number' ? cost.toFixed(1) : cost}</span></div><div class="result-item"><span class="result-label">Waypoints</span><span class="result-value">${route.length}</span></div></div><div style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:1.5px;margin-bottom:8px">Optimized Route</div>${routeHTML}`;
    resultBox.classList.add('show');
  } catch(e) { resultBox.innerHTML = `<p style="color:var(--neon-red)">Route optimization failed: ${e.message}</p>`; resultBox.classList.add('show'); }
  btn.disabled = false; btn.textContent = 'OPTIMIZE ROUTE';
}

async function loadFlights() {
  const body = document.getElementById('flights-body');
  try {
    const data = await api('/flights');
    const flights = data.flights || data || [];
    if (!Array.isArray(flights) || flights.length === 0) { body.innerHTML = '<p style="color:var(--text-dim)">No flight data.</p>'; return; }

    const trackedList = document.getElementById('tracked-list');
    const trackedCount = document.getElementById('tracked-count');
    if (trackedList) {
      trackedCount.textContent = flights.length;
      trackedList.innerHTML = flights.slice(0, 15).map(f => {
        const id = f.callsign || f.flight_number || f.id || '--';
        const type = f.aircraft || f.aircraft_type || '--';
        const term = f.terminal || 'T1';
        const gate = f.gate || '--';
        return `<div class="tracked-item"><span class="t-id">${id}</span><span class="t-type">${type}</span><span class="t-term">${term}</span><span class="t-gate">${gate}</span></div>`;
      }).join('');
    }

    if (flights.length > 0) {
      const f = flights[0];
      const fnEl = document.getElementById('sel-flight-number');
      if (fnEl) {
        fnEl.textContent = f.callsign || f.flight_number || 'GW177899';
        document.getElementById('sel-origin').textContent = f.origin || f.departure || 'BLR';
        document.getElementById('sel-dest').textContent = f.destination || f.arrival || 'DEL';
        document.getElementById('sel-speed').textContent = f.speed ? f.speed + ' kts' : '450 kts';
        document.getElementById('sel-altitude').textContent = f.altitude ? f.altitude.toLocaleString() + ' ft' : '35,000 ft';
      }
    }

    body.innerHTML = `<table class="data-table"><thead><tr><th>Callsign</th><th>Origin</th><th>Destination</th><th>Status</th><th>Altitude</th><th>Speed</th></tr></thead><tbody>${flights.slice(0, 25).map(f => {
      const status = f.status || 'unknown';
      const sc = status.toLowerCase();
      const sColor = sc.includes('en') || sc.includes('air') ? 'cyan' : sc.includes('land') ? 'green' : sc.includes('delay') || sc.includes('hold') ? 'yellow' : 'cyan';
      return `<tr><td><strong style="color:var(--text-bright)">${f.callsign || f.flight_number || f.id || '--'}</strong><br><span style="font-size:10px;color:var(--text-dim)">${f.airline || ''}</span></td><td>${f.origin || f.departure || '--'}</td><td>${f.destination || f.arrival || '--'}</td><td><span class="badge ${sColor}">${status}</span></td><td>${f.altitude ? f.altitude.toLocaleString() + ' ft' : '--'}</td><td>${f.speed ? f.speed + ' kts' : '--'}</td></tr>`;
    }).join('')}</tbody></table>`;
  } catch(e) { body.innerHTML = `<p style="color:var(--neon-red)">Failed: ${e.message}</p>`; }
}

async function loadDecisions() {
  const body = document.getElementById('decisions-body');
  try {
    const data = await api('/decisions/insights');
    if (!data || typeof data !== 'object') {
      body.innerHTML = '<p style="color:var(--text-dim);font-family:var(--font-mono)">No decision data available.</p>';
      return;
    }

    const insights = data.insights || [];
    const actions = data.controller_actions || [];
    const summary = data.summary || {};

    const sevColor = s => {
      const sl = (s || '').toLowerCase();
      return sl === 'critical' ? 'red' : sl === 'high' ? 'yellow' : sl === 'medium' ? 'cyan' : 'green';
    };
    const prioColor = p => {
      const pl = (p || '').toLowerCase();
      return pl === 'high' ? 'var(--neon-red)' : pl === 'medium' ? 'var(--neon-yellow)' : 'var(--neon-green)';
    };

    let html = '<div style="display:flex;flex-direction:column;gap:16px">';

    html += `<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px">
      <div style="padding:12px;background:rgba(255,68,85,0.08);border-radius:var(--radius-sm);text-align:center;border:1px solid rgba(255,68,85,0.15)">
        <div style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:1px">Critical</div>
        <div style="font-size:22px;font-weight:700;color:var(--neon-red)">${summary.critical || 0}</div>
      </div>
      <div style="padding:12px;background:rgba(255,204,0,0.08);border-radius:var(--radius-sm);text-align:center;border:1px solid rgba(255,204,0,0.15)">
        <div style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:1px">High</div>
        <div style="font-size:22px;font-weight:700;color:var(--neon-yellow)">${summary.high || 0}</div>
      </div>
      <div style="padding:12px;background:rgba(0,212,255,0.08);border-radius:var(--radius-sm);text-align:center;border:1px solid rgba(0,212,255,0.15)">
        <div style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:1px">Total Insights</div>
        <div style="font-size:22px;font-weight:700;color:var(--neon-cyan)">${summary.total_insights || insights.length}</div>
      </div>
      <div style="padding:12px;background:rgba(168,85,247,0.08);border-radius:var(--radius-sm);text-align:center;border:1px solid rgba(168,85,247,0.15)">
        <div style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:1px">Actions Pending</div>
        <div style="font-size:22px;font-weight:700;color:var(--neon-purple)">${summary.actions_pending || 0}</div>
      </div>
    </div>`;

    if (insights.length > 0) {
      html += '<div style="font-family:var(--font-mono);font-size:10px;font-weight:600;color:var(--text-bright);text-transform:uppercase;letter-spacing:1.5px;margin-top:4px">AI Insights</div>';
      insights.forEach(ins => {
        const sc = sevColor(ins.severity);
        html += `<div style="padding:14px;background:rgba(0,0,0,0.3);border-radius:var(--radius-sm);border-left:3px solid var(--neon-${sc})">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
            <div style="display:flex;align-items:center;gap:8px">
              <span style="font-size:16px">${ins.icon || ''}</span>
              <span style="font-family:var(--font-mono);font-size:12px;font-weight:700;color:var(--text-bright)">${ins.title || 'Insight'}</span>
            </div>
            <div style="display:flex;gap:6px;align-items:center">
              <span class="badge ${sc}">${(ins.severity || 'info').toUpperCase()}</span>
              <span style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim)">${ins.category || ''}</span>
            </div>
          </div>
          <div style="font-size:11px;color:var(--text-secondary);line-height:1.7;font-family:var(--font-mono);margin-bottom:8px">${ins.content || ''}</div>
          ${ins.actionable ? `<div style="padding:8px 10px;background:rgba(0,255,136,0.06);border-radius:var(--radius-sm);border:1px solid rgba(0,255,136,0.12);font-size:10px;line-height:1.5">
            <span style="color:var(--neon-green);font-weight:700;font-family:var(--font-mono)"> ACTION:</span>
            <span style="color:var(--text-secondary);font-family:var(--font-mono)"> ${ins.actionable}</span>
          </div>` : ''}
          <div style="display:flex;gap:12px;margin-top:6px;font-family:var(--font-mono);font-size:9px;color:var(--text-dim)">
            <span>Model: ${ins.model || '--'}</span>
            <span>ID: ${ins.id || '--'}</span>
          </div>
        </div>`;
      });
    }

    if (actions.length > 0) {
      html += '<div style="font-family:var(--font-mono);font-size:10px;font-weight:600;color:var(--text-bright);text-transform:uppercase;letter-spacing:1.5px;margin-top:4px">Controller Actions</div>';
      html += '<div style="display:flex;flex-direction:column;gap:6px">';
      actions.forEach(act => {
        const pc = prioColor(act.priority);
        const statusBadge = act.status === 'active' ? 'green' : act.status === 'monitoring' ? 'cyan' : 'yellow';
        html += `<div style="display:flex;align-items:center;gap:10px;padding:8px 12px;background:rgba(0,0,0,0.25);border-radius:var(--radius-sm);border-left:2px solid ${pc}">
          <span style="font-family:var(--font-mono);font-size:11px;color:var(--text-dim);min-width:40px">${act.time || '--'}</span>
          <span style="font-size:11px;color:var(--text-secondary);flex:1;font-family:var(--font-mono)">${act.action || '--'}</span>
          <span class="badge ${statusBadge}" style="font-size:9px">${(act.status || '').toUpperCase()}</span>
          <span style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim)">${act.source || ''}</span>
        </div>`;
      });
      html += '</div>';
    }

    html += '</div>';
    body.innerHTML = html;
  } catch(e) { body.innerHTML = `<p style="color:var(--neon-red);font-family:var(--font-mono)">Failed: ${e.message}</p>`; }
}

async function loadConflicts() {
  const body = document.getElementById('conflicts-body');
  try {
    const data = await api('/conflict/scan');
    if (!data || typeof data !== 'object') {
      body.innerHTML = '<p style="color:var(--text-dim);font-family:var(--font-mono)">No conflict data available.</p>';
      return;
    }

    const twin = data.digital_twin || {};
    const conflicts = data.conflicts || [];
    const summary = data.summary || {};

    const sevColor = s => {
      const sl = (s || '').toLowerCase();
      return sl === 'critical' ? 'red' : sl === 'high' ? 'yellow' : sl === 'medium' ? 'cyan' : 'green';
    };
    const prioColor = p => {
      const pl = (p || '').toLowerCase();
      return pl === 'urgent' ? 'var(--neon-red)' : pl === 'high' ? 'var(--neon-yellow)' : pl === 'advisory' ? 'var(--neon-cyan)' : 'var(--neon-green)';
    };

    let html = '<div style="display:flex;flex-direction:column;gap:16px">';

    html += `<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px">
      <div style="padding:14px;background:rgba(0,212,255,0.08);border-radius:var(--radius-sm);text-align:center;border:1px solid rgba(0,212,255,0.15)">
        <div style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:1px">Live Flights</div>
        <div style="font-size:24px;font-weight:700;color:var(--neon-cyan)">${twin.total_flights || 0}</div>
      </div>
      <div style="padding:14px;background:rgba(0,255,136,0.08);border-radius:var(--radius-sm);text-align:center;border:1px solid rgba(0,255,136,0.15)">
        <div style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:1px">Enroute</div>
        <div style="font-size:24px;font-weight:700;color:var(--neon-green)">${twin.enroute_flights || 0}</div>
      </div>
      <div style="padding:14px;background:${summary.critical > 0 ? 'rgba(255,68,85,0.12)' : 'rgba(255,204,0,0.08)'};border-radius:var(--radius-sm);text-align:center;border:1px solid ${summary.critical > 0 ? 'rgba(255,68,85,0.2)' : 'rgba(255,204,0,0.15)'}">
        <div style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:1px">Active Conflicts</div>
        <div style="font-size:24px;font-weight:700;color:${summary.total_conflicts > 0 ? 'var(--neon-red)' : 'var(--neon-green)'}">${summary.total_conflicts || 0}</div>
      </div>
      <div style="padding:14px;background:rgba(168,85,247,0.08);border-radius:var(--radius-sm);text-align:center;border:1px solid rgba(168,85,247,0.15)">
        <div style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim);text-transform:uppercase;letter-spacing:1px">Resolutions</div>
        <div style="font-size:24px;font-weight:700;color:var(--neon-purple)">${summary.resolutions_generated || 0}</div>
      </div>
    </div>`;

    const sectors = twin.sectors || [];
    if (sectors.length > 0) {
      html += '<div style="font-family:var(--font-mono);font-size:10px;font-weight:600;color:var(--text-bright);text-transform:uppercase;letter-spacing:1.5px;margin-top:4px">Digital Twin Sector State</div>';
      html += '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px">';
      sectors.forEach(s => {
        const sv = s.severity || 0;
        const barColor = sv >= 4.5 ? 'var(--neon-red)' : sv >= 3.5 ? 'var(--neon-yellow)' : sv >= 2 ? 'var(--neon-cyan)' : 'var(--neon-green)';
        const barWidth = Math.min(100, (sv / 5) * 100);
        html += `<div style="padding:10px 12px;background:rgba(0,0,0,0.3);border-radius:var(--radius-sm);border-left:3px solid ${barColor}">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
            <span style="font-family:var(--font-mono);font-size:11px;font-weight:600;color:var(--text-bright)">${s.sector_name || s.sector_id}</span>
            <span style="font-family:var(--font-mono);font-size:10px;color:${barColor}">${sv.toFixed(1)}</span>
          </div>
          <div class="progress-bar" style="height:4px;margin-bottom:4px"><div class="progress-fill" style="width:${barWidth}%;background:${barColor}"></div></div>
          <div style="display:flex;justify-content:space-between;font-family:var(--font-mono);font-size:9px;color:var(--text-dim)">
            <span>${s.traffic_count || 0} flights</span>
            <span>${s.severity_label || ''}</span>
          </div>
        </div>`;
      });
      html += '</div>';
    }

    if (conflicts.length > 0) {
      html += '<div style="font-family:var(--font-mono);font-size:10px;font-weight:600;color:var(--text-bright);text-transform:uppercase;letter-spacing:1.5px;margin-top:4px">Active Conflicts & AI Resolutions</div>';
      conflicts.forEach(c => {
        const sc = sevColor(c.severity);
        const isProx = c.type === 'proximity';
        const title = isProx
          ? `${c.flight_a} ↔ ${c.flight_b} — ${c.distance_nm} NM`
          : `${c.sector || 'Sector'} — Congestion ${c.congestion_score}`;
        const subtitle = isProx
          ? `Altitude separation: ${c.altitude_separation_ft} ft`
          : `Traffic count: ${c.traffic_count}`;

        html += `<div style="padding:14px;background:rgba(0,0,0,0.3);border-radius:var(--radius-sm);border-left:3px solid var(--neon-${sc})">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
            <div style="display:flex;align-items:center;gap:8px">
              <span style="font-family:var(--font-mono);font-size:12px;font-weight:700;color:var(--text-bright)">${title}</span>
            </div>
            <div style="display:flex;gap:6px;align-items:center">
              <span class="badge ${sc}">${(c.severity || '').toUpperCase()}</span>
              <span style="font-family:var(--font-mono);font-size:9px;color:var(--text-dim)">${c.type}</span>
            </div>
          </div>
          <div style="font-size:11px;color:var(--text-secondary);font-family:var(--font-mono);margin-bottom:10px">${subtitle}</div>`;

        if (c.resolutions && c.resolutions.length > 0) {
          c.resolutions.forEach(r => {
            const pc = prioColor(r.priority);
            html += `<div style="padding:8px 10px;background:rgba(0,0,0,0.25);border-radius:var(--radius-sm);border-left:2px solid ${pc};margin-bottom:4px;display:flex;align-items:flex-start;gap:10px">
              <div style="min-width:fit-content">
                <span style="font-family:var(--font-mono);font-size:10px;font-weight:700;color:${pc}">${r.action}</span>
                <span class="badge ${r.priority === 'urgent' ? 'red' : r.priority === 'high' ? 'yellow' : 'green'}" style="font-size:8px;margin-left:6px">${(r.priority || '').toUpperCase()}</span>
              </div>
              <span style="font-family:var(--font-mono);font-size:10px;color:var(--text-secondary);line-height:1.5">${r.detail}</span>
            </div>`;
          });
        }
        html += '</div>';
      });
    } else {
      html += `<div style="padding:20px;text-align:center;background:rgba(0,255,136,0.06);border-radius:var(--radius-sm);border:1px solid rgba(0,255,136,0.12)">
        <div style="font-size:20px;margin-bottom:6px;color:var(--neon-green);font-weight:700;font-family:var(--font-mono)">AIRSPACE CLEAR</div>
        <div style="font-size:11px;color:var(--text-secondary);font-family:var(--font-mono)">No proximity or congestion conflicts detected. ${twin.enroute_flights || 0} flights monitored.</div>
      </div>`;
    }

    html += `<div style="display:flex;gap:12px;font-family:var(--font-mono);font-size:9px;color:var(--text-dim);justify-content:flex-end;margin-top:4px">
      <span>Engine: Digital Twin Conflict Resolver</span>
      <span>Updated: ${twin.timestamp ? new Date(twin.timestamp).toLocaleTimeString() : '--'}</span>
      <span>Source: ${data.source || 'AI'}</span>
    </div>`;

    html += '</div>';
    body.innerHTML = html;
  } catch(e) { body.innerHTML = `<p style="color:var(--neon-red);font-family:var(--font-mono)">Failed: ${e.message}</p>`; }
}

document.addEventListener('DOMContentLoaded', () => {
  updateClock();
  setInterval(updateClock, 1000);
  initRadar();

  document.querySelectorAll('.viewbtn[data-view]').forEach(btn => {
    btn.addEventListener('click', () => switchView(btn.dataset.view));
  });

  loadOverview();
  loadAirports();
  loadFlights();
});
