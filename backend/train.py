"""
Training Pipeline — Generates data, trains models, evaluates, and saves.

Usage:
    python train.py
"""

import os
import sys
import json
import time

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.synthetic_generator import generate_congestion_data, generate_health_data
from models.congestion_model import CongestionPredictor
from models.health_model import HealthPredictor
from models.trajectory_optimizer import TrajectoryOptimizer
from config import (
    CONGESTION_MODEL_PATH, CONGESTION_SCALER_PATH,
    HEALTH_MODEL_PATH, HEALTH_SCALER_PATH,
    CONGESTION_TRAINING_SAMPLES, HEALTH_TRAINING_SAMPLES,
    MODEL_DIR
)


def train_congestion_model():
    """Train and evaluate the congestion prediction model."""
    print("=" * 60)
    print("CONGESTION PREDICTION MODEL — RandomForestRegressor")
    print("=" * 60)
    
    # Generate data
    print(f"\n📊 Generating {CONGESTION_TRAINING_SAMPLES} training samples...")
    df = generate_congestion_data(CONGESTION_TRAINING_SAMPLES)
    print(f"   Features: {list(df.columns[1:-1])}")
    print(f"   Target: severity (0.0 - 5.0)")
    print(f"   Data shape: {df.shape}")
    print(f"   Severity distribution:")
    print(f"     Mean: {df['severity'].mean():.2f}")
    print(f"     Std:  {df['severity'].std():.2f}")
    print(f"     Min:  {df['severity'].min():.2f}")
    print(f"     Max:  {df['severity'].max():.2f}")
    
    # Train
    print(f"\n🔧 Training RandomForestRegressor (150 trees, max_depth=12)...")
    start = time.time()
    predictor = CongestionPredictor()
    metrics = predictor.train(df)
    elapsed = time.time() - start
    print(f"   Training time: {elapsed:.1f}s")
    
    # Metrics
    print(f"\n📈 Evaluation Metrics:")
    print(f"   R² Score:  {metrics['r2_score']}")
    print(f"   MAE:       {metrics['mae']}")
    print(f"   Train/Test: {metrics['train_samples']}/{metrics['test_samples']}")
    
    print(f"\n🔑 Feature Importances:")
    sorted_imp = sorted(metrics['feature_importances'].items(), key=lambda x: x[1], reverse=True)
    for feat, imp in sorted_imp:
        bar = '█' * int(imp * 50)
        print(f"   {feat:25s} {imp:.4f} {bar}")
    
    # Save
    predictor.save(CONGESTION_MODEL_PATH, CONGESTION_SCALER_PATH)
    print(f"\n💾 Model saved to {CONGESTION_MODEL_PATH}")
    
    # Test prediction
    print(f"\n🧪 Test Prediction (high-congestion scenario):")
    test_result = predictor.predict({
        'hour': 18, 'traffic_count': 90, 'weather_severity': 4,
        'runway_count': 2, 'capacity_pct': 92, 'recent_disruptions': 5,
        'is_hub': 1, 'geopolitical_risk': 4, 'wind_speed': 35, 'visibility': 2
    })
    print(f"   Severity: {test_result['severity']} ({test_result['severity_label']})")
    print(f"   Confidence: {test_result['confidence']}")
    print(f"   Forecasts: {json.dumps(test_result['forecasts'], indent=2)}")
    
    return predictor, metrics


def train_health_model():
    """Train and evaluate the health prediction model."""
    print("\n" + "=" * 60)
    print("AIRCRAFT HEALTH MODEL — GradientBoosting (Regressor + Classifier)")
    print("=" * 60)
    
    # Generate data
    print(f"\n📊 Generating {HEALTH_TRAINING_SAMPLES} training samples...")
    df = generate_health_data(HEALTH_TRAINING_SAMPLES)
    print(f"   Features: {list(df.columns[1:-2])}")
    print(f"   Targets: risk_score (0-100), fault_category (0-4)")
    print(f"   Data shape: {df.shape}")
    print(f"   Risk score distribution:")
    print(f"     Mean: {df['risk_score'].mean():.1f}")
    print(f"     Std:  {df['risk_score'].std():.1f}")
    print(f"   Fault category distribution:")
    for cat, count in df['fault_category'].value_counts().sort_index().items():
        print(f"     {cat}: {count} ({count/len(df)*100:.1f}%)")
    
    # Train
    print(f"\n🔧 Training GradientBoosting models...")
    start = time.time()
    predictor = HealthPredictor()
    metrics = predictor.train(df)
    elapsed = time.time() - start
    print(f"   Training time: {elapsed:.1f}s")
    
    # Metrics
    print(f"\n📈 Risk Score Model Metrics:")
    print(f"   R² Score: {metrics['risk_model']['r2_score']}")
    print(f"   MAE:      {metrics['risk_model']['mae']}")
    
    print(f"\n📈 Fault Classifier Metrics:")
    print(f"   Accuracy: {metrics['fault_model']['accuracy']}")
    
    print(f"\n🔑 Feature Importances (Risk Model):")
    sorted_imp = sorted(metrics['feature_importances'].items(), key=lambda x: x[1], reverse=True)
    for feat, imp in sorted_imp[:8]:
        bar = '█' * int(imp * 50)
        print(f"   {feat:30s} {imp:.4f} {bar}")
    
    # Save
    predictor.save(HEALTH_MODEL_PATH, HEALTH_SCALER_PATH)
    print(f"\n💾 Model saved to {HEALTH_MODEL_PATH}")
    
    # Test prediction
    print(f"\n🧪 Test Prediction (aging A380 in hot climate):")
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
    print(f"   System Health: {json.dumps(test_result['system_health'], indent=2)}")
    print(f"   Predicted Issues: {len(test_result['predicted_issues'])}")
    print(f"   Action: {test_result['recommended_action']} ({test_result['action_priority']})")
    
    return predictor, metrics


def test_trajectory_optimizer():
    """Test the trajectory optimization engine."""
    print("\n" + "=" * 60)
    print("TRAJECTORY OPTIMIZER — Weighted A* Pathfinding")
    print("=" * 60)
    
    optimizer = TrajectoryOptimizer()
    
    test_routes = [
        ('LHR', 'SIN'), ('FRA', 'HKG'), ('BOM', 'DXB'), ('DEL', 'DOH'),
        ('LHR', 'BOM'), ('CDG', 'BKK')
    ]
    
    print(f"\n🧭 Available airports: {optimizer.get_available_routes()}")
    print(f"\n📊 Optimizing {len(test_routes)} routes...\n")
    
    for origin, dest in test_routes:
        result = optimizer.optimize(origin, dest)
        if 'error' in result:
            print(f"   ❌ {origin}→{dest}: {result['error']}")
            continue
        
        comp = result['comparison']
        orig = result['original_route']
        opt = result['optimized_route']
        
        print(f"   ✈ {origin} → {dest}")
        print(f"     Direct:    {orig['distance_nm']} NM | Penalty: {orig['zone_penalty']}")
        print(f"     Optimized: {opt['distance_nm']} NM | Via {' → '.join(opt['path'])}")
        print(f"     Savings:   Dist: {comp['distance_diff_nm']:+.0f} NM | "
              f"Time: {comp['time_diff_min']:+.0f} min | "
              f"Safety: {comp['safety_score']}% | "
              f"Priority: {comp['priority']}")
        print(f"     Reason:    {result['recommendation']}")
        print()
    
    return optimizer


if __name__ == '__main__':
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    print("🛩️  SKYPULSE AI — MODEL TRAINING PIPELINE")
    print("=" * 60)
    
    # Train congestion model
    cong_predictor, cong_metrics = train_congestion_model()
    
    # Train health model
    health_predictor, health_metrics = train_health_model()
    
    # Test trajectory optimizer
    traj_optimizer = test_trajectory_optimizer()
    
    # Summary
    print("\n" + "=" * 60)
    print("✅ TRAINING COMPLETE")
    print("=" * 60)
    print(f"   Congestion: R²={cong_metrics['r2_score']}, MAE={cong_metrics['mae']}")
    print(f"   Health Risk: R²={health_metrics['risk_model']['r2_score']}, MAE={health_metrics['risk_model']['mae']}")
    print(f"   Health Fault: Accuracy={health_metrics['fault_model']['accuracy']}")
    print(f"   Trajectory: A* optimizer ready with {len(traj_optimizer.get_available_routes())} airports")
    print(f"\n   Models saved to: {MODEL_DIR}")
    print(f"\n   Start the server with: python app.py")
