# VECTOR

### Aviation Intelligence & Flight Operations Platform

A flight operations dashboard for monitoring aircraft activity, analysing airspace conditions, predicting congestion, assessing fleet health, detecting potential conflicts, and exploring optimized flight routes.


![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Backend-Flask-000000?style=flat-square&logo=flask&logoColor=white)
![scikit--learn](https://img.shields.io/badge/ML-scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![JavaScript](https://img.shields.io/badge/Frontend-JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=222222)
![License](https://img.shields.io/badge/License-MIT-informational?style=flat-square)


---

## Overview

VECTOR brings several flight-operations capabilities together in one dashboard. It combines a Flask API with machine-learning models and route-search logic to provide a single place to inspect flight information, evaluate sector congestion, review aircraft health estimates, scan for potential conflicts, and compare route options.

The project is built as an exploration of how data processing, predictive models, and aviation-oriented algorithms can support operational awareness. It is a prototype and research project, not a certified air traffic management or flight-safety system.

## What it does

| Area | Description |
| --- | --- |
| **Flight monitoring** | Retrieves flight records through the AviationStack API and presents available flight and aircraft details. |
| **Congestion prediction** | Uses a stacked regression ensemble to estimate airspace-sector congestion and generate forecast outputs. |
| **Aircraft health** | Applies regression and classification models to estimate aircraft health risk and possible fault categories from the supplied telemetry features. |
| **Trajectory optimization** | Searches for routes using a grid-based A* approach with great-circle distance calculations and configured penalty zones. |
| **Airspace risk** | Calculates risk scores for configured airspace zones. |
| **Conflict scanning** | Projects aircraft positions and evaluates potential proximity conflicts using the available flight and sector data. |
| **Decision insights** | Collects model and operational outputs into dashboard-oriented insights. |
| **Model registry** | Stores model versions, metrics, validation reports, and production-version metadata. |

## Dashboard

The interface is organised around the following views:

- **Radar View** — radar-style overview of the current flight dataset.
- **Overview** — summary indicators and model information.
- **Flights** — flight records and available aircraft details.
- **Congestion** — sector-level congestion prediction.
- **Health** — aircraft health estimates.
- **Trajectory** — route optimization between supported airports.
- **Decisions** — generated operational insights.
- **Conflicts** — potential conflict scan results.

> The dashboard's radar presentation is a visual overview, not a certified surveillance display. The application does not replace primary radar, ADS-B surveillance, or air traffic control systems.

## How it is built

```text
VECTOR
│
├── Dashboard
│   ├── index.html
│   ├── dashboard.css
│   └── dashboard.js
│
├── Flask API
│   ├── Flight data routes
│   ├── Congestion routes
│   ├── Aircraft health routes
│   ├── Trajectory routes
│   ├── Airspace risk routes
│   ├── Decision insight routes
│   └── Conflict scan routes
│
└── Intelligence layer
    ├── Congestion prediction model
    ├── Aircraft health models
    ├── Trajectory optimizer (A*)
    ├── Temporal state manager
    ├── Telemetry / training-data generation
    └── Model registry
```

### Technology

**Backend**
- Python
- Flask
- Flask-CORS
- Requests

**Machine learning and data**
- scikit-learn
- NumPy
- pandas
- SciPy
- Joblib

**Frontend**
- HTML
- CSS
- JavaScript

**External data**
- AviationStack API for flight data

## Getting started

### Requirements

- Python 3.10 or newer
- pip
- A modern web browser
- An AviationStack API key for the flight-data integration

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/vector.git
cd vector
```

Replace `<your-username>` with your GitHub username.

### 2. Set up the backend

```bash
cd backend

python -m venv .venv
```

Activate the virtual environment:

**Windows (PowerShell)**

```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure the flight-data API

The flight integration uses AviationStack. Add your own API key to the backend configuration before starting the server.

The current code reads the AviationStack key from `AVIATIONSTACK_API_KEY` in `backend/config.py`. Do not publish your personal API key or commit it to Git. For a public deployment, move the key to an environment variable and load it at runtime.

### 4. Start the backend

From the `backend` directory:

```bash
python app.py
```

The API starts at:

```text
http://localhost:5000
```

On its first startup, the backend may load the model versions included in `backend/saved_models/registry`. If a usable production model is unavailable, the application can train a model during initialization.

### 5. Start the dashboard

Open a second terminal in the repository root and run:

```bash
python -m http.server 8080
```

Then visit:

```text
http://localhost:8080
```

Keep the backend running while using the dashboard. The frontend sends API requests to `http://localhost:5000`.

## API

The Flask backend exposes the following routes:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/` | API information and model details |
| `GET` | `/api/flights` | Retrieve available flight records |
| `GET` | `/api/flights/stats` | Flight summary statistics |
| `GET` | `/api/congestion/predict` | Get sector congestion predictions |
| `POST` | `/api/congestion/predict/sector` | Predict congestion for supplied sector data |
| `GET` | `/api/congestion/history` | Retrieve stored temporal congestion history |
| `GET` | `/api/health` | Get fleet health estimates |
| `GET` | `/api/health/<registration>` | Get an individual aircraft health estimate |
| `POST` | `/api/trajectory/optimize` | Optimize a route between two airports |
| `POST` | `/api/trajectory/optimize/batch` | Optimize multiple route pairs |
| `GET` | `/api/trajectory/airports` | List supported airports |
| `GET` | `/api/trajectory/defaults` | Get configured default routes |
| `GET` | `/api/airspace/risks` | Get configured airspace risk results |
| `GET` | `/api/decisions/insights` | Retrieve generated decision insights |
| `GET` | `/api/conflict/scan` | Run the potential conflict scan |

### Example: optimize a route

```bash
curl -X POST http://localhost:5000/api/trajectory/optimize \
  -H "Content-Type: application/json" \
  -d "{\"origin\":\"BLR\",\"destination\":\"DEL\"}"
```

Use airport codes returned by `/api/trajectory/airports` when testing other routes.

## Machine-learning and algorithm notes

### Congestion model

The congestion predictor is implemented as a stacked ensemble. Its base layer combines:

- Random Forest Regressor
- Gradient Boosting Regressor
- Ridge Regression

A Gradient Boosting model acts as the meta-estimator. The training pipeline records evaluation metrics and model-version information in the model registry.

### Aircraft health models

The health module uses Gradient Boosting models for two prediction tasks:

- Regression for a health-risk estimate.
- Classification for a fault category and associated class probabilities.

### Trajectory optimizer

The route optimizer uses a grid-based A* search. It evaluates candidate points using great-circle distance calculations and configured penalty areas, then returns route information for supported airport pairs.

## Project structure

```text
vector/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── requirements.txt
│   ├── train.py
│   ├── data/
│   │   └── telemetry_generator.py
│   ├── models/
│   │   ├── congestion_model.py
│   │   ├── health_model.py
│   │   ├── model_registry.py
│   │   ├── realtime_features.py
│   │   ├── temporal_state.py
│   │   └── trajectory_optimizer.py
│   ├── routes/
│   │   ├── airspace.py
│   │   ├── conflict.py
│   │   ├── congestion.py
│   │   ├── decisions.py
│   │   ├── flights.py
│   │   ├── health.py
│   │   └── trajectory.py
│   └── saved_models/
│       └── registry/
├── src/
│   └── utils/
│       └── api.js
├── dashboard.css
├── dashboard.js
├── index.html
└── README.md
```

## Data and prototype limitations

A few implementation details are important when interpreting the dashboard:

- Flight records are requested from AviationStack. Live position fields depend on the data returned by the API. When live coordinates are unavailable, the backend estimates a position from the route and flight status.
- Congestion and aircraft-health models are trained using generated project data. Their outputs should be treated as prototype estimates, not validated operational predictions.
- Airspace penalty and weather zones used by the route optimizer are configured in the code; they are not a live feed of official restrictions or weather.
- Conflict scans operate on the flight data and assumptions available to this application. They are not an approved separation-assurance tool.
- The project does not currently provide certified aviation procedures, regulatory compliance, or safety guarantees.

These boundaries are part of the current implementation and should be considered before using the outputs for any real-world decision.

## Security

Before making the repository public:

- Replace any API key present in the local configuration and revoke or rotate any key that has already been exposed.
- Keep credentials in environment variables or a local, untracked `.env` file.
- Do not commit secrets, personal data, or private operational datasets.
- Disable Flask debug mode and configure CORS origins appropriately before deployment.

## Contributing

Contributions, bug reports, and suggestions are welcome.

1. Fork the repository.
2. Create a branch: `git checkout -b feature/your-change`
3. Commit your changes: `git commit -m "Add your change"`
4. Push the branch: `git push origin feature/your-change`
5. Open a pull request.

## Disclaimer

VECTOR is an educational and experimental software project. It is not intended for use in live air traffic control, aircraft dispatch, flight planning, maintenance release, or any safety-critical aviation operation. Always rely on approved aviation systems, official data, and qualified personnel for operational decisions.

---



**VECTOR** · Aviation intelligence, explored through software.
