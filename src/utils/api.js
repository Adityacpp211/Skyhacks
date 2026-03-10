/**
 * API Service — Fetches data from the Python ML backend.
 * Backend runs on http://localhost:5000
 */

const API_BASE = 'http://localhost:5000/api';

async function fetchJSON(url, options = {}) {
    try {
        const res = await fetch(url, {
            headers: { 'Content-Type': 'application/json' },
            ...options
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return await res.json();
    } catch (err) {
        console.warn(`API fetch failed: ${url}`, err.message);
        return null;
    }
}

/** Flights API */
export async function fetchFlights() {
    return fetchJSON(`${API_BASE}/flights`);
}

export async function fetchFlightStats() {
    return fetchJSON(`${API_BASE}/flights/stats`);
}

/** Congestion Prediction API (ML) */
export async function fetchCongestionPredictions() {
    return fetchJSON(`${API_BASE}/congestion/predict`);
}

export async function fetchSectorPrediction(sectorData) {
    return fetchJSON(`${API_BASE}/congestion/predict/sector`, {
        method: 'POST',
        body: JSON.stringify(sectorData)
    });
}

/** Aircraft Health Prediction API (ML) */
export async function fetchFleetHealth() {
    return fetchJSON(`${API_BASE}/health`);
}

export async function fetchAircraftHealth(registration) {
    return fetchJSON(`${API_BASE}/health/${registration}`);
}

/** Trajectory Optimization API (A*) */
export async function fetchTrajectoryOptimization(origin, destination) {
    return fetchJSON(`${API_BASE}/trajectory/optimize`, {
        method: 'POST',
        body: JSON.stringify({ origin, destination })
    });
}

export async function fetchDefaultRoutes() {
    return fetchJSON(`${API_BASE}/trajectory/defaults`);
}

export async function fetchAvailableAirports() {
    return fetchJSON(`${API_BASE}/trajectory/airports`);
}

/** Airspace Intelligence API */
export async function fetchAirspaceRisks() {
    return fetchJSON(`${API_BASE}/airspace/risks`);
}

/** Decision Support API */
export async function fetchDecisionInsights() {
    return fetchJSON(`${API_BASE}/decisions/insights`);
}
