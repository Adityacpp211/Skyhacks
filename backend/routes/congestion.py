"""Congestion prediction API route — uses trained ML model."""

import random
from flask import Blueprint, jsonify, request

congestion_bp = Blueprint('congestion', __name__)

# Reference to the global predictor (set by app.py during startup)
_predictor = None

SECTORS = [
    {'sector_id': 'arabian-gulf', 'sector_name': 'Arabian Gulf', 'lat': 25.5, 'lng': 53,
     'base_traffic': 90, 'runway_count': 2, 'is_hub': 1, 'geopolitical_risk': 4},
    {'sector_id': 'south-china-sea', 'sector_name': 'South China Sea', 'lat': 18, 'lng': 114,
     'base_traffic': 75, 'runway_count': 2, 'is_hub': 1, 'geopolitical_risk': 0},
    {'sector_id': 'arabian-sea', 'sector_name': 'Arabian Sea', 'lat': 18, 'lng': 65,
     'base_traffic': 55, 'runway_count': 1, 'is_hub': 0, 'geopolitical_risk': 2},
    {'sector_id': 'east-med', 'sector_name': 'Eastern Mediterranean', 'lat': 34, 'lng': 33,
     'base_traffic': 60, 'runway_count': 3, 'is_hub': 0, 'geopolitical_risk': 4},
    {'sector_id': 'west-india', 'sector_name': 'Western India (BOM/DEL)', 'lat': 23, 'lng': 73,
     'base_traffic': 45, 'runway_count': 3, 'is_hub': 1, 'geopolitical_risk': 0},
    {'sector_id': 'north-atlantic', 'sector_name': 'North Atlantic Track', 'lat': 50, 'lng': -30,
     'base_traffic': 40, 'runway_count': 4, 'is_hub': 0, 'geopolitical_risk': 0},
    {'sector_id': 'east-asia', 'sector_name': 'East Asia Approaches', 'lat': 28, 'lng': 120,
     'base_traffic': 65, 'runway_count': 2, 'is_hub': 1, 'geopolitical_risk': 1},
    {'sector_id': 'us-northeast', 'sector_name': 'US Northeast Corridor', 'lat': 41, 'lng': -74,
     'base_traffic': 50, 'runway_count': 7, 'is_hub': 1, 'geopolitical_risk': 0},
]


def set_predictor(predictor):
    global _predictor
    _predictor = predictor


def _build_sector_features(sector):
    """Build feature dict for a sector with current conditions."""
    from datetime import datetime
    hour = datetime.now().hour
    
    # Simulate current traffic with some jitter
    traffic = int(sector['base_traffic'] * random.uniform(0.8, 1.2))
    weather = random.choices([0, 1, 2, 3, 4], weights=[30, 25, 20, 15, 10])[0]
    
    # Known conditions from the March 2 scenario
    if sector['sector_id'] == 'arabian-gulf':
        traffic = random.randint(85, 95)
        weather = random.randint(2, 4)
    elif sector['sector_id'] == 'south-china-sea':
        traffic = random.randint(70, 85)
        weather = random.randint(2, 3)
    elif sector['sector_id'] == 'us-northeast':
        weather = random.randint(3, 4)  # blizzard
    
    capacity_pct = min(100, traffic / 100 * 100)
    disruptions = random.randint(0, 5) if sector['geopolitical_risk'] > 2 else random.randint(0, 2)
    
    return {
        **sector,
        'hour': hour,
        'traffic_count': traffic,
        'weather_severity': weather,
        'runway_count': sector['runway_count'],
        'capacity_pct': capacity_pct,
        'recent_disruptions': disruptions,
        'is_hub': sector['is_hub'],
        'geopolitical_risk': sector['geopolitical_risk'],
        'wind_speed': random.uniform(5, 45),
        'visibility': random.uniform(2, 10),
    }


@congestion_bp.route('/api/congestion/predict')
def predict_congestion():
    if _predictor is None or not _predictor.is_trained:
        return jsonify({'error': 'Model not loaded'}), 503
    
    sector_features = [_build_sector_features(s) for s in SECTORS]
    predictions = _predictor.predict_all_sectors(sector_features)
    
    # Calculate global stats
    avg_severity = sum(p['severity'] for p in predictions) / len(predictions)
    critical_count = sum(1 for p in predictions if p['severity'] >= 3.5)
    
    return jsonify({
        'predictions': predictions,
        'global_stats': {
            'avg_severity': round(avg_severity, 2),
            'critical_sectors': critical_count,
            'total_sectors': len(predictions),
            'model_confidence': round(sum(p['confidence'] for p in predictions) / len(predictions), 2)
        },
        'model_info': {
            'type': 'RandomForestRegressor',
            'trees': 150,
            'r2_score': _predictor.metrics.get('r2_score', 'N/A'),
            'mae': _predictor.metrics.get('mae', 'N/A')
        }
    })


@congestion_bp.route('/api/congestion/predict/sector', methods=['POST'])
def predict_sector():
    """Predict congestion for custom sector parameters."""
    if _predictor is None:
        return jsonify({'error': 'Model not loaded'}), 503
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    prediction = _predictor.predict(data)
    return jsonify(prediction)
