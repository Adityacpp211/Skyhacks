
import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.telemetry_generator import generate_congestion_data, generate_health_data
from models.congestion_model import CongestionPredictor
from models.health_model import HealthPredictor
from models.trajectory_optimizer import TrajectoryOptimizer
from models.model_registry import ModelRegistry
from config import (
    CONGESTION_MODEL_PATH, CONGESTION_SCALER_PATH,
    HEALTH_MODEL_PATH, HEALTH_SCALER_PATH,
    CONGESTION_TRAINING_SAMPLES, HEALTH_TRAINING_SAMPLES,
    MODEL_DIR, HOLDOUT_FRACTION
)

def train_congestion_model(registry: ModelRegistry):
    print("=" * 60)
    print("CONGESTION MODEL -- Stacked Ensemble (RF + GBR + Ridge -> Meta-GBR)")
    print("=" * 60)

    print(f"\n Generating {CONGESTION_TRAINING_SAMPLES} training samples (22 features)...")
    full_df = generate_congestion_data(CONGESTION_TRAINING_SAMPLES)

    holdout_n = max(200, int(len(full_df) * HOLDOUT_FRACTION))
    holdout_df = full_df.sample(n=holdout_n, random_state=99)
    train_df = full_df.drop(holdout_df.index)
    print(f"   Train set: {len(train_df)} | Holdout set: {len(holdout_df)}")

    feature_cols = [c for c in train_df.columns if c not in ('sector_id', 'severity')]
    print(f"   Features ({len(feature_cols)}): {feature_cols}")
    print(f"   Target: severity (0.0 - 5.0)")
    print(f"   Severity distribution:")
    print(f"     Mean: {train_df['severity'].mean():.2f}")
    print(f"     Std:  {train_df['severity'].std():.2f}")
    print(f"     Min:  {train_df['severity'].min():.2f}")
    print(f"     Max:  {train_df['severity'].max():.2f}")

    print(f"\n Training stacked ensemble...")
    print(f"   Base layer: RF(200 trees, depth=16) + GBR(300 est, depth=6) + Ridge")
    print(f"   Meta layer: GBR(50 est, depth=4)")
    start = time.time()
    predictor = CongestionPredictor()
    metrics = predictor.train(train_df)
    elapsed = time.time() - start
    print(f"   Training time: {elapsed:.1f}s")

    print(f"\n Ensemble Evaluation Metrics:")
    print(f"   Ensemble R2:  {metrics['r2_score']}")
    print(f"   Ensemble MAE: {metrics['mae']}")
    print(f"   Residual Std: {metrics.get('residual_std', 'N/A')}")
    print(f"   CV R2 Mean:   {metrics.get('cv_r2_mean', 'N/A')} +/- {metrics.get('cv_r2_std', 'N/A')}")

    print(f"\n Base Model Metrics:")
    for name, m in metrics['base_models'].items():
        print(f"   {name:8s} R2={m['r2']:.4f}  MAE={m['mae']:.4f}")

    print(f"\n Feature Importances (RF):")
    sorted_imp = sorted(metrics['feature_importances'].items(), key=lambda x: x[1], reverse=True)
    for feat, imp in sorted_imp:
        bar = '#' * int(imp * 50)
        print(f"   {feat:32s} {imp:.4f} {bar}")

    print(f"\n Registering model...")
    reg_report = registry.register('congestion', predictor, metrics, train_df)
    version = reg_report['version']

    print(f"\n Running validation gates...")
    val_report = registry.validate('congestion', version, holdout_data=holdout_df)

    if val_report['passed']:
        registry.promote('congestion', version, stage='production')
    else:
        print(f"    Model failed validation -- NOT promoted")
        print(f"   Failed gates: {[c['gate'] for c in val_report['checks'] if not c['passed']]}")
        predictor.save(CONGESTION_MODEL_PATH, CONGESTION_SCALER_PATH)
        print(f"    Saved to legacy path anyway (no production model exists otherwise)")

    print(f"\n Test Predictions:")

    print(f"\n   High-congestion scenario:")
    test_result = predictor.predict({
        'hour': 18, 'hour_sin': -1.0, 'hour_cos': 1.0, 'day_of_week': 1,
        'traffic_count': 90, 'traffic_density': 1.2,
        'weather_severity': 4, 'runway_count': 2, 'capacity_pct': 92,
        'recent_disruptions': 5, 'is_hub': 1, 'geopolitical_risk': 4,
        'wind_speed': 35, 'visibility': 2,
        'speed_variance': 55, 'heading_entropy': 0.85,
        'altitude_layer_saturation': 0.8, 'arrival_vs_departure_ratio': 0.75,
        'trend_5m': 0.3, 'trend_15m': 0.2,
        'rolling_severity_15m': 3.5, 'peak_severity_1h': 4.0,
    })
    print(f"   Severity: {test_result['severity']} ({test_result['severity_label']})")
    print(f"   Confidence: {test_result['confidence']}")
    print(f"   Prediction Intervals: 80%=[{test_result['prediction_intervals']['p80']['lower']}, "
          f"{test_result['prediction_intervals']['p80']['upper']}]  "
          f"95%=[{test_result['prediction_intervals']['p95']['lower']}, "
          f"{test_result['prediction_intervals']['p95']['upper']}]")

    print(f"\n   Low-congestion scenario:")
    test_result_low = predictor.predict({
        'hour': 3, 'hour_sin': 0.707, 'hour_cos': 0.707, 'day_of_week': 6,
        'traffic_count': 12, 'traffic_density': 0.1,
        'weather_severity': 0, 'runway_count': 4, 'capacity_pct': 15,
        'recent_disruptions': 0, 'is_hub': 0, 'geopolitical_risk': 0,
        'wind_speed': 8, 'visibility': 9,
        'speed_variance': 12, 'heading_entropy': 0.3,
        'altitude_layer_saturation': 0.15, 'arrival_vs_departure_ratio': 0.5,
        'trend_5m': 0.0, 'trend_15m': 0.0,
        'rolling_severity_15m': 0.5, 'peak_severity_1h': 1.0,
    })
    print(f"   Severity: {test_result_low['severity']} ({test_result_low['severity_label']})")
    print(f"   Confidence: {test_result_low['confidence']}")

    print(f"\n   Forecast (high scenario, 4 horizons):")
    for fc in test_result['forecasts']:
        print(f"   +{fc['time_minutes']:3d}min: severity={fc['severity']} "
              f"(conf={fc['confidence']}) traffic={fc['projected_traffic']}")

    return predictor, metrics

def train_health_model(registry: ModelRegistry):
    print("\n" + "=" * 60)
    print("AIRCRAFT HEALTH MODEL -- GradientBoosting (Regressor + Classifier)")
    print("=" * 60)

    print(f"\n Generating {HEALTH_TRAINING_SAMPLES} training samples...")
    full_df = generate_health_data(HEALTH_TRAINING_SAMPLES)

    holdout_n = max(100, int(len(full_df) * HOLDOUT_FRACTION))
    holdout_df = full_df.sample(n=holdout_n, random_state=99)
    train_df = full_df.drop(holdout_df.index)
    print(f"   Train set: {len(train_df)} | Holdout set: {len(holdout_df)}")

    print(f"   Features: {list(train_df.columns[1:-2])}")
    print(f"   Targets: risk_score (0-100), fault_category (0-4)")
    print(f"   Risk score distribution:")
    print(f"     Mean: {train_df['risk_score'].mean():.1f}")
    print(f"     Std:  {train_df['risk_score'].std():.1f}")
    print(f"   Fault category distribution:")
    for cat, count in train_df['fault_category'].value_counts().sort_index().items():
        print(f"     {cat}: {count} ({count/len(train_df)*100:.1f}%)")

    print(f"\n Training GradientBoosting models...")
    start = time.time()
    predictor = HealthPredictor()
    metrics = predictor.train(train_df)
    elapsed = time.time() - start
    print(f"   Training time: {elapsed:.1f}s")

    print(f"\n Risk Score Model Metrics:")
    print(f"   R2 Score: {metrics['risk_model']['r2_score']}")
    print(f"   MAE:      {metrics['risk_model']['mae']}")

    print(f"\n Fault Classifier Metrics:")
    print(f"   Accuracy: {metrics['fault_model']['accuracy']}")

    print(f"\n Feature Importances (Risk Model):")
    sorted_imp = sorted(metrics['feature_importances'].items(), key=lambda x: x[1], reverse=True)
    for feat, imp in sorted_imp[:8]:
        bar = '#' * int(imp * 50)
        print(f"   {feat:30s} {imp:.4f} {bar}")

    print(f"\n Registering model...")
    reg_report = registry.register('health', predictor, metrics, train_df)
    version = reg_report['version']

    print(f"\n Running validation gates...")
    val_report = registry.validate('health', version, holdout_data=holdout_df)

    if val_report['passed']:
        registry.promote('health', version, stage='production')
    else:
        print(f"    Model failed validation -- NOT promoted")
        predictor.save(HEALTH_MODEL_PATH, HEALTH_SCALER_PATH)
        print(f"    Saved to legacy path as fallback")

    print(f"\n Test Prediction (aging A380 in hot climate):")
    test_result = predictor.predict({
        'total_flight_hours': 48000,
        'aircraft_age_years': 10,
        'days_since_maintenance': 90,
        'engine_temp_celsius': 1020,
        'engine_vibration_mm_s': 1.4,
        'oil_pressure_psi': 38,
        'n1_speed_pct': 90,
        'hydraulic_pressure_psi': 2750,
        'hydraulic_fluid_pct': 82,
        'electrical_voltage': 113,
        'electrical_load_pct': 72,
        'is_long_haul': 1,
        'is_hot_climate': 1
    })
    print(f"   Risk Score: {test_result['risk_score']}% ({test_result['risk_label']})")
    print(f"   Fault Category: {test_result['fault_category']}")
    print(f"   Overall Health: {test_result['overall_health']}%")

    return predictor, metrics

def test_trajectory_optimizer():
    print("\n" + "=" * 60)
    print("TRAJECTORY OPTIMIZER -- Weighted A* Pathfinding")
    print("=" * 60)

    optimizer = TrajectoryOptimizer()

    test_routes = [
        ('LHR', 'SIN'), ('FRA', 'HKG'), ('BOM', 'DXB'), ('DEL', 'DOH'),
        ('LHR', 'BOM'), ('CDG', 'BKK')
    ]

    print(f"\n Available airports: {optimizer.get_available_routes()}")
    print(f"\n Optimizing {len(test_routes)} routes...\n")

    for origin, dest in test_routes:
        result = optimizer.optimize(origin, dest)
        if 'error' in result:
            print(f"    {origin}->{dest}: {result['error']}")
            continue

        comp = result['comparison']
        orig = result['original_route']
        opt = result['optimized_route']

        print(f"    {origin} -> {dest}")
        print(f"     Direct:    {orig['distance_nm']} NM | Penalty: {orig['zone_penalty']}")
        print(f"     Optimized: {opt['distance_nm']} NM | Via {' -> '.join(opt['path'])}")
        print(f"     Savings:   Dist: {comp['distance_diff_nm']:+.0f} NM | "
              f"Time: {comp['time_diff_min']:+.0f} min | "
              f"Safety: {comp['safety_score']}% | "
              f"Priority: {comp['priority']}")
        print(f"     Reason:    {result['recommendation']}")
        print()

    return optimizer

if __name__ == '__main__':
    os.makedirs(MODEL_DIR, exist_ok=True)

    print("TUMKUR AERO MODEL PIPELINE v2.1")
    print("=" * 60)

    registry = ModelRegistry()
    print(f" Model Registry initialised at: {registry.registry_dir}")

    for model_name in ['congestion', 'health']:
        retrain_check = registry.should_retrain(model_name)
        if retrain_check['should_retrain']:
            print(f"    {model_name}: retrain recommended -- "
                  f"{retrain_check['reasons']}")
        else:
            print(f"    {model_name}: {retrain_check['reasons'][0]}")

    print()

    cong_predictor, cong_metrics = train_congestion_model(registry)

    health_predictor, health_metrics = train_health_model(registry)

    traj_optimizer = test_trajectory_optimizer()

    print("\n" + "=" * 60)
    print(" MODEL REGISTRY STATUS")
    print("=" * 60)
    status = registry.get_status()
    for name, info in status.items():
        print(f"   {name}:")
        print(f"     Production: v{info['production_version'] or 'none'}")
        print(f"     Total versions: {info['total_versions']}")
        print(f"     All versions: {info['versions']}")

    print("\n" + "=" * 60)
    print(" TRAINING COMPLETE")
    print("=" * 60)
    print(f"   Congestion Ensemble:")
    print(f"     R2={cong_metrics['r2_score']}, MAE={cong_metrics['mae']}")
    print(f"     Residual Std={cong_metrics.get('residual_std', 'N/A')}")
    print(f"     RF R2={cong_metrics['base_models']['rf']['r2']}, "
          f"GBR R2={cong_metrics['base_models']['gbr']['r2']}, "
          f"Ridge R2={cong_metrics['base_models']['ridge']['r2']}")
    print(f"     Features: {cong_metrics['n_features']}")
    print(f"   Health Risk: R2={health_metrics['risk_model']['r2_score']}, MAE={health_metrics['risk_model']['mae']}")
    print(f"   Health Fault: Accuracy={health_metrics['fault_model']['accuracy']}")
    print(f"   Trajectory: A* optimizer ready with {len(traj_optimizer.get_available_routes())} airports")
    print(f"\n   Models saved to: {MODEL_DIR}")
    print(f"   Registry: {registry.registry_dir}")
    print(f"\n   Start the server with: python app.py")
