// Header component
import { formatTime, formatDate } from '../utils/formatters.js';

const pageTitles = {
    'overview': 'Global Overview',
    'air-traffic': 'Real-Time Air Traffic',
    'airspace': 'Airspace Intelligence',
    'congestion': 'Congestion Prediction',
    'trajectory': 'Trajectory Optimization',
    'health': 'Aircraft Health Monitor',
    'decisions': 'Decision Support Center'
};

const pageSubtitles = {
    'overview': 'AI-Driven Aviation Intelligence System',
    'air-traffic': 'Live ADS-B & Radar Tracking',
    'airspace': 'Weather · NOTAMs · Risk Assessment',
    'congestion': 'ML-Powered 15-120min Forecasting',
    'trajectory': 'Fuel-Optimal Route Analysis',
    'health': 'Predictive Maintenance Engine',
    'decisions': 'Alerts · Insights · Actions'
};

export function renderHeader(container, route, alertCount) {
    const title = pageTitles[route] || 'Dashboard';
    const subtitle = pageSubtitles[route] || '';

    container.innerHTML = `
    <div class="header-left">
      <div>
        <div class="header-title">${title}</div>
        <div class="header-subtitle">${subtitle}</div>
      </div>
    </div>
    <div class="header-right">
      <div class="header-live">
        <span class="live-dot"></span>
        LIVE
      </div>
      <div class="header-time" id="header-clock">${formatDate()} · ${formatTime()}</div>
      <div class="alert-count-badge" id="alert-badge" title="Active Alerts">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>
          <path d="M13.73 21a2 2 0 0 1-3.46 0"></path>
        </svg>
        <span class="count">${alertCount}</span>
      </div>
    </div>
  `;
}

export function updateClock() {
    const el = document.getElementById('header-clock');
    if (el) {
        el.textContent = `${formatDate()} · ${formatTime()}`;
    }
}
