// Main Application Entry Point
import './styles/variables.css';
import './styles/global.css';
import './styles/layout.css';
import './styles/components.css';
import './styles/map.css';

import { renderSidebar } from './components/sidebar.js';
import { renderHeader, updateClock } from './components/header.js';
import { startScenarioAlerts } from './components/alerts.js';
import { registerRoute, navigate, initRouter, getCurrentRoute, onNavigate } from './router.js';

import { initFlights, updateFlightPositions } from './data/flights.js';
import { initHealthData, updateHealthData } from './data/health.js';

import { renderOverview } from './modules/overview.js';
import { renderAirTraffic, cleanupAirTraffic } from './modules/airTraffic.js';
import { renderAirspace } from './modules/airspace.js';
import { renderCongestion } from './modules/congestion.js';
import { renderTrajectory } from './modules/trajectory.js';
import { renderHealth } from './modules/health.js';
import { renderDecisions } from './modules/decisions.js';

// Initialize data
initFlights(85);
initHealthData();

// Register all routes
registerRoute('overview', renderOverview);
registerRoute('air-traffic', renderAirTraffic);
registerRoute('airspace', renderAirspace);
registerRoute('congestion', renderCongestion);
registerRoute('trajectory', renderTrajectory);
registerRoute('health', renderHealth);
registerRoute('decisions', renderDecisions);

// Updates sidebar and header for a given route
function updateShell(route) {
  const sidebar = document.getElementById('sidebar');
  const header = document.getElementById('header');
  renderSidebar(sidebar, route, handleNavigate);
  renderHeader(header, route, 5);
}

// Navigation handler — called when user clicks sidebar
function handleNavigate(route) {
  // Cleanup previous module
  const prev = getCurrentRoute();
  if (prev === 'air-traffic') {
    cleanupAirTraffic();
  }

  navigate(route, true); // skipCallback=true since we handle shell here
  updateShell(route);
}

// Register callback for hash-change driven navigation (URL bar, back/forward)
onNavigate((route) => {
  updateShell(route);
});

// Initialize router
initRouter();

// Initial render
const initialRoute = getCurrentRoute() || 'overview';
handleNavigate(initialRoute);

// Clock update every second
setInterval(updateClock, 1000);

// Flight position updates every 3 seconds
setInterval(() => {
  updateFlightPositions();
}, 3000);

// Health data updates every 10 seconds
setInterval(() => {
  updateHealthData();
}, 10000);

// Start scenario alerts with delays
setTimeout(() => {
  startScenarioAlerts();
}, 2000);

console.log('🛩️ SkyPulse AI initialized — Aviation Intelligence System Online');

