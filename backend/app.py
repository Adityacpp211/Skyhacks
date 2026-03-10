"""
SkyPulse AI — Flask Backend Entry Point

Loads trained ML models and serves prediction APIs.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify
from flask_cors import CORS

from config import (
    CONGESTION_MODEL_PATH, CONGESTION_SCALER_PATH,
    HEALTH_MODEL_PATH, HEALTH_SCALER_PATH,
    PORT, DEBUG
)
from models.congestion_model import CongestionPredictor
from models.health_model import HealthPredictor
from models.trajectory_optimizer import TrajectoryOptimizer

from routes.flights import flights_bp
from routes.congestion import congestion_bp, set_predictor as set_congestion_predictor
from routes.health import health_bp, set_predictor as set_health_predictor
from routes.trajectory import trajectory_bp, set_optimizer
from routes.airspace import airspace_bp
from routes.decisions import decisions_bp, set_predictors


def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Register blueprints
    app.register_blueprint(flights_bp)
    app.register_blueprint(congestion_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(trajectory_bp)
    app.register_blueprint(airspace_bp)
    app.register_blueprint(decisions_bp)

    # Load ML models
    print("Loading ML models...")

    # Congestion model
    congestion_predictor = CongestionPredictor()
    if os.path.exists(CONGESTION_MODEL_PATH):
        congestion_predictor.load(CONGESTION_MODEL_PATH, CONGESTION_SCALER_PATH)
        print(f"   Congestion model loaded from {CONGESTION_MODEL_PATH}")
    else:
        print("   Congestion model not found. Training inline...")
        from data.synthetic_generator import generate_congestion_data
        df = generate_congestion_data(5000)
        metrics = congestion_predictor.train(df)
        congestion_predictor.save(CONGESTION_MODEL_PATH, CONGESTION_SCALER_PATH)
        print(f"   Congestion model trained (R2={metrics['r2_score']}, MAE={metrics['mae']})")
    set_congestion_predictor(congestion_predictor)

    # Health model
    health_predictor = HealthPredictor()
    if os.path.exists(HEALTH_MODEL_PATH):
        health_predictor.load(HEALTH_MODEL_PATH, HEALTH_SCALER_PATH)
        print(f"   Health model loaded from {HEALTH_MODEL_PATH}")
    else:
        print("   Health model not found. Training inline...")
        from data.synthetic_generator import generate_health_data
        df = generate_health_data(3000)
        metrics = health_predictor.train(df)
        health_predictor.save(HEALTH_MODEL_PATH, HEALTH_SCALER_PATH)
        print(f"   Health model trained (Risk R2={metrics['risk_model']['r2_score']}, "
              f"Fault Acc={metrics['fault_model']['accuracy']})")
    set_health_predictor(health_predictor)

    # Trajectory optimizer (no training needed — algorithmic)
    trajectory_optimizer = TrajectoryOptimizer()
    set_optimizer(trajectory_optimizer)
    print(f"   Trajectory optimizer ready ({len(trajectory_optimizer.get_available_routes())} airports)")

    # Set decision support predictors
    set_predictors(congestion_predictor, health_predictor)

    # Root endpoint
    @app.route('/')
    def index():
        return jsonify({
            'name': 'SkyPulse AI — Aviation Intelligence API',
            'version': '1.0.0',
            'models': {
                'congestion': 'RandomForestRegressor (150 trees)',
                'health_risk': 'GradientBoostingRegressor',
                'health_fault': 'GradientBoostingClassifier',
                'trajectory': 'A* Weighted Pathfinding'
            },
            'endpoints': [
                'GET  /api/flights',
                'GET  /api/flights/stats',
                'GET  /api/congestion/predict',
                'POST /api/congestion/predict/sector',
                'GET  /api/health',
                'GET  /api/health/<registration>',
                'POST /api/trajectory/optimize',
                'POST /api/trajectory/optimize/batch',
                'GET  /api/trajectory/airports',
                'GET  /api/trajectory/defaults',
                'GET  /api/airspace/risks',
                'GET  /api/decisions/insights',
            ]
        })

    print("\nSkyPulse AI Backend Ready")
    print(f"   Server: http://localhost:{PORT}")
    print(f"   Models: Congestion (RF), Health (GB), Trajectory (A*)")

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=PORT, debug=DEBUG)
