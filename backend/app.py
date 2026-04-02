import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify
from flask_cors import CORS

from config import PORT, DEBUG
from models.congestion_model import CongestionPredictor
from models.health_model import HealthPredictor
from models.trajectory_optimizer import TrajectoryOptimizer
from models.temporal_state import TemporalStateManager
from models.model_registry import ModelRegistry

from routes.flights import flights_bp
from routes.congestion import congestion_bp, set_predictor as set_congestion_predictor, set_temporal_manager
from routes.health import health_bp, set_predictor as set_health_predictor
from routes.trajectory import trajectory_bp, set_optimizer
from routes.airspace import airspace_bp
from routes.decisions import decisions_bp, set_predictors
from routes.conflict import conflict_bp, set_predictors as set_conflict_predictors

def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    app.register_blueprint(flights_bp)
    app.register_blueprint(congestion_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(trajectory_bp)
    app.register_blueprint(airspace_bp)
    app.register_blueprint(decisions_bp)
    app.register_blueprint(conflict_bp)

    print("Initializing Tumkur Aero MLOps Pipeline...")
    registry = ModelRegistry()

    # Load Congestion Model
    print("Loading Congestion Model...")
    congestion_predictor = CongestionPredictor()
    prod_version_congestion = registry.get_production_version('congestion')
    
    if prod_version_congestion:
        vdir = registry._version_dir('congestion', prod_version_congestion)
        model_path = os.path.join(vdir, 'model.joblib')
        scaler_path = os.path.join(vdir, 'scaler.joblib')
        congestion_predictor.load(model_path, scaler_path)
        if congestion_predictor.is_trained:
            print(f"   Loaded Congestion Model v{prod_version_congestion} from registry.")
            print(f"   Architecture: Stacked Ensemble (RF+GBR+Ridge -> Meta-GBR)")
        else:
            print("   Model in registry is legacy or corrupted. Retraining...")
            prod_version_congestion = None
            
    if not prod_version_congestion or not congestion_predictor.is_trained:
        print("   No valid production congestion model found. Training inline...")
        from train import train_congestion_model
        congestion_predictor, _ = train_congestion_model(registry)

    set_congestion_predictor(congestion_predictor)

    # Initialize Temporal State Engine
    temporal_manager = TemporalStateManager(max_history_per_sector=60)
    set_temporal_manager(temporal_manager)
    print(f"   Temporal state engine initialized (60-snapshot ring buffer per sector)")

    # Load Health Model
    print("Loading Health Model...")
    health_predictor = HealthPredictor()
    prod_version_health = registry.get_production_version('health')
    
    if prod_version_health:
        vdir = registry._version_dir('health', prod_version_health)
        model_path = os.path.join(vdir, 'model.joblib')
        scaler_path = os.path.join(vdir, 'scaler.joblib')
        health_predictor.load(model_path, scaler_path)
        print(f"   Loaded Health Model v{prod_version_health} from registry.")
    else:
        print("   No production health model found. Training inline...")
        from train import train_health_model
        health_predictor, _ = train_health_model(registry)

    set_health_predictor(health_predictor)

    # Trajectory Optimizer
    print("Initializing Trajectory Optimizer...")
    trajectory_optimizer = TrajectoryOptimizer()
    set_optimizer(trajectory_optimizer)
    print(f"   Trajectory optimizer ready ({len(trajectory_optimizer.get_available_routes())} airports)")

    set_predictors(congestion_predictor, health_predictor)
    set_conflict_predictors(congestion_predictor, health_predictor)

    @app.route('/')
    def index():
        return jsonify({
            'name': 'Tumkur Aero -- Flight Ops API',
            'version': '2.1.0',
            'models': {
                'congestion': f'Stacked Ensemble (RF+GBR+Ridge -> Meta-GBR) -- 22 features (v{registry.get_production_version("congestion") or "inline"})',
                'health_risk': f'GradientBoostingRegressor (v{registry.get_production_version("health") or "inline"})',
                'health_fault': f'GradientBoostingClassifier (v{registry.get_production_version("health") or "inline"})',
                'trajectory': 'Dynamic Fine-Mesh Grid A* with Great Circle Physics'
            },
            'endpoints': [
                'GET  /api/flights',
                'GET  /api/flights/stats',
                'GET  /api/congestion/predict',
                'POST /api/congestion/predict/sector',
                'GET  /api/congestion/history',
                'GET  /api/health',
                'GET  /api/health/<registration>',
                'POST /api/trajectory/optimize',
                'POST /api/trajectory/optimize/batch',
                'GET  /api/trajectory/airports',
                'GET  /api/trajectory/defaults',
                'GET  /api/airspace/risks',
                'GET  /api/decisions/insights',
                'GET  /api/conflict/scan',
            ]
        })

    print("\nTumkur Aero Backend Ready")
    print(f"   Server: http://localhost:{PORT}")
    print(f"   Models: Congestion (v{registry.get_production_version('congestion') or 'inline'}), Health (v{registry.get_production_version('health') or 'inline'}), Trajectory (A*)")

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=PORT, debug=DEBUG)
