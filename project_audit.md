# Tumkur Aero — Full Project Audit

A comprehensive list of every problem found across the codebase, organized by category, with explanations of why each issue would prevent this project from being taken seriously in the aerospace domain.

---

## 1. Bugs — Things That Are Actively Broken

### 1.1 Congestion Prediction Crashes on the Frontend
**Files:** [dashboard.js](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/dashboard.js) (L270-293), [congestion_model.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/models/congestion_model.py) (L166-172), [congestion.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/congestion.py) (L102-113)

The frontend sends `aircraft_count`, `avg_speed`, `avg_altitude`, `sector_size` — but the ML model expects `traffic_count`, `weather_severity`, `hour`, etc. The keys don't match, so user input is silently ignored and defaults are used.

The backend returns [severity](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/models/congestion_model.py#186-192) (a float like `3.45`) and [severity_label](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/models/congestion_model.py#186-192) (a string like `"High"`). But [dashboard.js](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/dashboard.js) reads `data.congestion_score` / `data.predicted_congestion` / `data.score` — none of which exist. It then tries `.toLowerCase()` on the float `data.severity`, which crashes with a TypeError, triggering the `catch` block and showing an error alert.

### 1.2 Health Tab Data Key Mismatch
**Files:** [dashboard.js](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/dashboard.js) (L296-310), [health.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/health.py) (L83-125)

The frontend looks for `data.aircraft` or `data.fleet`, but the backend returns the fleet array under `data.fleet`. The health table tries to access `a.health_score` or `a.health`, but the actual key is `a.overall_health`. It tries `a.engine_temp` but the actual path is `a.sensor_data.engine_temp`. It looks for `a.fuel_efficiency` which doesn't exist at all. And `a.fault_predicted` doesn't exist — the actual key is `a.fault_category`. **Result: the health table renders but with mostly `--` and wrong values.**

### 1.3 Decisions Tab Doesn't Render Insights
**Files:** [dashboard.js](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/dashboard.js) (L403-418), [decisions.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/decisions.py) (L122-141)

The frontend does `for (const [key, value] of Object.entries(data))` and skips [status](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/models/health_model.py#291-296). But the backend returns a structured object with keys [insights](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/decisions.py#122-142), `controller_actions`, `summary`, `report`. The code renders these as raw JSON blobs inside `<div>` elements — not as readable insight cards. The rich insight data (titles, severity badges, actionable recommendations) is completely wasted.

### 1.4 Duplicate Import
**File:** [congestion_model.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/models/congestion_model.py) (L9-10)

`import numpy as np` appears twice. Minor but sloppy.

### 1.5 Trajectory Optimizer KeyError
**File:** [trajectory_optimizer.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/models/trajectory_optimizer.py) (L260)

`float(direct.get('safety_score', 50.0))` — but [get_direct_route()](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/models/trajectory_optimizer.py#183-200) never returns a `safety_score` key. This always falls back to `50.0`, making the priority logic unreliable.

---

## 2. Fake / Simulated Data — Nothing Is Real

> [!CAUTION]
> This is the single biggest reason the project cannot outshine in aerospace. **Every data source is fabricated.**

### 2.1 Flights Are 100% Random
**File:** [flights.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/flights.py) (L41-82)

All 85 flights are randomly generated at server startup. Callsigns are random (`EK` + random 3-digit number), positions are interpolated between random airports with jitter, statuses are weighted-random. There is **zero** connection to any real ADS-B feed, FlightAware, OpenSky, or any other data source. The [_update_flights()](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/flights.py#85-100) function just adds tiny random deltas to positions.

### 2.2 Health Telemetry Is Random Noise
**File:** [health.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/health.py) (L64-80)

Sensor readings (engine temp, vibration, oil pressure, etc.) are generated with `random.gauss()` on every API call. They are not persistent — the same aircraft returns different readings on every refresh. This makes the "predictive maintenance" claim meaningless because there is no time-series history.

### 2.3 Training Data Is Synthetic
**File:** [telemetry_generator.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/data/telemetry_generator.py)

Both [generate_congestion_data()](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/data/telemetry_generator.py#31-100) and [generate_health_data()](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/data/telemetry_generator.py#111-207) create training data from `random.choice()` and `np.random.normal()`. The model is trained on fake data, predicting fake patterns, for fake inputs. **The entire ML pipeline is a circular fiction.**

### 2.4 Decision Insights Are Hardcoded Strings
**File:** [decisions.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/decisions.py) (L18-107, L110-119)

Every "AI insight" is a manually written string. The [_generate_insights()](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/decisions.py#18-108) function doesn't call either model. The `_congestion_predictor` and `_health_predictor` references are set but **never used**. Controller actions are a static list with hardcoded timestamps like `23:38`.

### 2.5 Airspace Data Is Static
**File:** [airspace.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/airspace.py)

Restricted zones, weather zones, and NOTAMs are all static Python dicts. They never change, never expire, and aren't sourced from real NOTAM databases or meteorological services.

---

## 3. ML Model Weaknesses

### 3.1 Model Trains on Its Own Output Formula
The severity score in [telemetry_generator.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/data/telemetry_generator.py) is computed with a deterministic formula + small noise. The RandomForest then learns to replicate that exact formula. It will always report high R² because it's memorizing a simple algebraic relationship. **This isn't learning from real-world patterns — it's curve-fitting a known equation.**

### 3.2 No Model Versioning or Validation
There is no:
- Model registry or versioning
- A/B testing framework
- Drift detection
- Holdout validation on real operational data
- Automated retraining pipeline

### 3.3 RandomForest Forecasts Use Random Noise as Time Simulation
**File:** [congestion_model.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/models/congestion_model.py) (L142-164)

The 15/30/60/120-minute "forecasts" just add `np.random.normal(0, 0.05)` to the current traffic count and multiply by a linear `decay` factor. This is not a time-series forecast — it's the same prediction with random jitter and a shrinking multiplier.

### 3.4 Confidence Metric Is Ad-Hoc
**File:** [congestion_model.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/models/congestion_model.py) (L138)

`confidence = 1.0 - (std(tree_predictions) / 2.5)` — dividing by `2.5` is a magic number. The health model uses entropy-based confidence (better), but the congestion model does not.

---

## 4. Architecture & Engineering Problems

### 4.1 No Database
All data lives in Python variables. Flights are generated on startup and lost on restart. There is no persistence, no audit trail, no query capability.

### 4.2 No Authentication or Authorization
Every API endpoint is wide open. In real aerospace, access control is critical for safety data.

### 4.3 No WebSocket / Real-Time Push
The frontend polls APIs via `fetch()`. There's no WebSocket, no Server-Sent Events, no real-time data streaming. The radar blips are purely decorative canvas animations, unconnected to any data.

### 4.4 No Error Handling on Backend Routes
Backend routes generally catch nothing. If the model throws during prediction, the server returns a 500 with a Python traceback.

### 4.5 No Logging
No structured logging anywhere. No request logging, no model inference logging, no audit log.

### 4.6 Debug Mode in Production
**File:** [config.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/config.py) (L15)

`DEBUG = True` is hardcoded. Flask debug mode exposes an interactive debugger and reloader.

### 4.7 No Tests
There are zero unit tests, zero integration tests, zero end-to-end tests in the entire project.

### 4.8 `node_modules` and Unused Framework Setup
The root has [package.json](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/package.json), [package-lock.json](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/package-lock.json), `node_modules/`, `src/`, `public/` — suggesting a React/Vite scaffold that's unused. The app is just [index.html](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/index.html) + [dashboard.js](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/dashboard.js). This is dead weight.

---

## 5. Frontend / UI Problems

### 5.1 Radar Is Decorative Only
The radar canvas animation (L26-183 in [dashboard.js](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/dashboard.js)) draws random blips at fixed angles. These blips are **not** connected to the flights API. The triangle markers are hardcoded positions. The radar is pure eye candy with no data backing.

### 5.2 No Map Visualization
An aerospace dashboard without a map is like a car without wheels. There is no Leaflet, Mapbox, Cesium, or any geospatial visualization. Flight positions have lat/lng but are never plotted on a map.

### 5.3 Trajectory Route Has No Visual
The A* optimizer computes routes with waypoint coordinates, but the frontend just lists waypoint names as text dots. There is no map drawing the route path.

### 5.4 No Responsive Design for Ops Use
The dashboard is not optimized for large control-room monitors or multi-monitor setups, which is the standard in real ATC/ops environments.

### 5.5 Congestion Form Fields Don't Match Model
The form has fields for "Aircraft Count", "Avg Speed", "Avg Altitude", "Sector Size" — but the model features are `traffic_count`, `weather_severity`, `hour`, `runway_count`, `capacity_pct`, `recent_disruptions`, etc. The form doesn't let users input the features the model actually uses.

---

## 6. Domain Credibility Gaps — Why It Can't "Outshine" in Aerospace

### 6.1 No Real Data Integration
Real aerospace platforms ingest:
- **ADS-B feeds** (OpenSky, FlightAware, ADS-B Exchange)
- **METAR/TAF** weather data from NWS/NOAA
- **NOTAM feeds** from FAA/EUROCONTROL
- **ACARS** telemetry for health
- **Radar/multilateration** data

This project has zero external data sources. Everything is `random.choice()`.

### 6.2 No Compliance With Aviation Standards
Real systems must comply with:
- **DO-178C** (software assurance for airborne systems)
- **ED-153** (ATM system requirements)
- **ASTERIX** (surveillance data format)
- **FIXM/AIXM** (flight/aeronautical info exchange)

This project uses freeform JSON with no schema validation.

### 6.3 No Temporal Modeling
Aerospace prediction requires time-series analysis (LSTM, Transformers, or at minimum ARIMA). This project uses a RandomForest on static snapshots — it has no concept of "what happened 5 minutes ago" affecting "what will happen next."

### 6.4 No Multi-Agent Coordination
Real ATC involves conflict detection and resolution (CD&R), separation assurance, and coordination between FIR sectors. This project has an A* pathfinder that works in isolation with no concept of multiple aircraft sharing airspace.

### 6.5 No Simulation / What-If Scenarios
Serious aerospace tools allow operators to simulate "what happens if DXB closes for 6 hours?" with cascading effects. This project's insights are hardcoded strings that don't respond to actual conditions.

### 6.6 Claims of Real Sources Are False
**File:** [decisions.py](file:///c:/Users/Lenovo/OneDrive/Desktop/Adi-hackathon/tumkur/backend/routes/decisions.py) (L138)

`'data_sources': ['ADS-B Exchange', 'Flightradar24', 'NWS', 'ML Models']` — the system claims to use ADS-B Exchange, Flightradar24, and NWS, but there is **zero integration** with any of these. This is misleading.

---

## Summary Table

| Category | Count | Severity |
|---|---|---|
| Active Bugs (broken features) | 5 | 🔴 Critical |
| Fake/Simulated Data | 5 | 🔴 Critical |
| ML Weaknesses | 4 | 🟡 Moderate |
| Architecture Problems | 8 | 🟡 Moderate |
| Frontend/UI Issues | 5 | 🟡 Moderate |
| Domain Credibility Gaps | 6 | 🔴 Critical |
| **Total** | **33** | |

> [!IMPORTANT]
> The core issue is that this project is a **UI prototype with a demo backend**. It looks like an aerospace tool but has no connection to real data, no aviation-standard compliance, and several broken features. To compete in the aerospace space, it would need real data feeds, proper time-series ML, map visualization, separation assurance logic, and standards compliance.
