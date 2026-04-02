
import math
from datetime import datetime
from flask import Blueprint, jsonify, request

congestion_bp = Blueprint('congestion', __name__)

_predictor = None
_temporal_manager = None

SECTORS = [
    {'sector_id': 'arabian-gulf', 'sector_name': 'Arabian Gulf', 'lat': 25.5, 'lng': 53,
     'lat_range': (23, 28), 'lng_range': (48, 56),
     'base_traffic': 90, 'runway_count': 2, 'is_hub': 1, 'geopolitical_risk': 4},
    {'sector_id': 'south-china-sea', 'sector_name': 'South China Sea', 'lat': 18, 'lng': 114,
     'lat_range': (12, 24), 'lng_range': (108, 120),
     'base_traffic': 75, 'runway_count': 2, 'is_hub': 1, 'geopolitical_risk': 0},
    {'sector_id': 'arabian-sea', 'sector_name': 'Arabian Sea', 'lat': 18, 'lng': 65,
     'lat_range': (10, 25), 'lng_range': (55, 75),
     'base_traffic': 55, 'runway_count': 1, 'is_hub': 0, 'geopolitical_risk': 2},
    {'sector_id': 'east-med', 'sector_name': 'Eastern Mediterranean', 'lat': 34, 'lng': 33,
     'lat_range': (29, 38), 'lng_range': (25, 40),
     'base_traffic': 60, 'runway_count': 3, 'is_hub': 0, 'geopolitical_risk': 4},
    {'sector_id': 'west-india', 'sector_name': 'Western India (BOM/DEL)', 'lat': 23, 'lng': 73,
     'lat_range': (18, 30), 'lng_range': (68, 80),
     'base_traffic': 45, 'runway_count': 3, 'is_hub': 1, 'geopolitical_risk': 0},
    {'sector_id': 'north-atlantic', 'sector_name': 'North Atlantic Track', 'lat': 50, 'lng': -30,
     'lat_range': (40, 60), 'lng_range': (-60, 0),
     'base_traffic': 40, 'runway_count': 4, 'is_hub': 0, 'geopolitical_risk': 0},
    {'sector_id': 'east-asia', 'sector_name': 'East Asia Approaches', 'lat': 28, 'lng': 120,
     'lat_range': (20, 38), 'lng_range': (115, 130),
     'base_traffic': 65, 'runway_count': 2, 'is_hub': 1, 'geopolitical_risk': 1},
    {'sector_id': 'us-northeast', 'sector_name': 'US Northeast Corridor', 'lat': 41, 'lng': -74,
     'lat_range': (38, 45), 'lng_range': (-80, -70),
     'base_traffic': 50, 'runway_count': 7, 'is_hub': 1, 'geopolitical_risk': 0},
]

SECTOR_DEMAND_PROFILES = {
    'arabian-gulf': {'peaks': [8, 14, 22], 'amplitudes': [0.9, 0.7, 1.0]},
    'south-china-sea': {'peaks': [6, 12, 18], 'amplitudes': [0.8, 1.0, 0.7]},
    'arabian-sea': {'peaks': [7, 15], 'amplitudes': [0.8, 0.9]},
    'east-med': {'peaks': [7, 13, 19], 'amplitudes': [0.8, 0.9, 0.6]},
    'west-india': {'peaks': [6, 10, 18, 22], 'amplitudes': [0.7, 0.9, 1.0, 0.6]},
    'north-atlantic': {'peaks': [10, 22], 'amplitudes': [1.0, 0.8]},
    'east-asia': {'peaks': [7, 12, 17], 'amplitudes': [0.9, 0.8, 1.0]},
    'us-northeast': {'peaks': [8, 12, 17], 'amplitudes': [1.0, 0.8, 0.9]},
}


def set_predictor(predictor):
    global _predictor
    _predictor = predictor

def set_temporal_manager(manager):
    global _temporal_manager
    _temporal_manager = manager


def _multi_peak_demand(hour, peaks, amplitudes):
    total = 0.3
    for pk, amp in zip(peaks, amplitudes):
        total += amp * 0.5 * (1.0 + math.cos(2 * math.pi * (hour - pk) / 12.0))
    return total / (1.0 + len(peaks) * 0.5)


def _build_sector_features(sector, live_flights=None):
    if live_flights:
        from models.realtime_features import extract_all_features, compute_data_quality

        temporal_state = None
        if _temporal_manager:
            temporal_state = _temporal_manager.get_temporal_features(sector['sector_id'])

        features = extract_all_features(sector, live_flights, temporal_state)
        data_quality = compute_data_quality(sector, live_flights)

        features['sector_id'] = sector['sector_id']
        features['sector_name'] = sector['sector_name']
        features['lat'] = sector['lat']
        features['lng'] = sector['lng']
        features['lat_range'] = sector['lat_range']
        features['lng_range'] = sector['lng_range']
        features['base_traffic'] = sector['base_traffic']
        features['_data_quality'] = data_quality
        return features
    else:
        now = datetime.now()
        hour = now.hour
        minute = now.minute
        fractional_hour = hour + minute / 60.0
        day_of_week = now.weekday()

        profile = SECTOR_DEMAND_PROFILES.get(
            sector['sector_id'],
            {'peaks': [8, 18], 'amplitudes': [1.0, 0.8]}
        )

        demand = _multi_peak_demand(fractional_hour, profile['peaks'], profile['amplitudes'])
        is_weekend = day_of_week >= 5
        weekend_factor = 0.82 if is_weekend else 1.0
        traffic = max(5, int(sector['base_traffic'] * demand * weekend_factor))

        temporal_state = None
        if _temporal_manager:
            temporal_state = _temporal_manager.get_temporal_features(sector['sector_id'])

        lat_span = sector['lat_range'][1] - sector['lat_range'][0]
        lng_span = sector['lng_range'][1] - sector['lng_range'][0]
        area = max(1.0, lat_span * lng_span)

        runway_count = sector['runway_count']
        max_cap = runway_count * 30
        cap_raw = (traffic / max(max_cap, 1)) * 100.0
        capacity_pct = min(100.0, 100.0 / (1.0 + math.exp(-0.08 * (cap_raw - 60.0))))

        features = {
            'hour': float(hour),
            'hour_sin': round(math.sin(2 * math.pi * hour / 24.0), 6),
            'hour_cos': round(math.cos(2 * math.pi * hour / 24.0), 6),
            'day_of_week': float(day_of_week),
            'traffic_count': float(traffic),
            'traffic_density': round(traffic / area, 4),
            'weather_severity': 0.0,
            'runway_count': float(runway_count),
            'capacity_pct': round(capacity_pct, 1),
            'recent_disruptions': 0.0,
            'is_hub': float(sector['is_hub']),
            'geopolitical_risk': float(sector['geopolitical_risk']),
            'wind_speed': 10.0,
            'visibility': 8.0,
            'speed_variance': round(15.0 + traffic * 0.15, 1),
            'heading_entropy': round(min(1.0, 0.25 + 0.35 * min(1.0, traffic / 100.0)), 4),
            'altitude_layer_saturation': round(min(1.0, 0.08 + 0.5 * min(1.0, traffic / 100.0)), 4),
            'arrival_vs_departure_ratio': 0.5,
            'trend_5m': temporal_state.get('trend_5m', 0.0) if temporal_state else 0.0,
            'trend_15m': temporal_state.get('trend_15m', 0.0) if temporal_state else 0.0,
            'rolling_severity_15m': temporal_state.get('rolling_avg_15m', 0.0) if temporal_state else 0.0,
            'peak_severity_1h': temporal_state.get('peak_severity_1h', 0.0) if temporal_state else 0.0,
        }

        features['sector_id'] = sector['sector_id']
        features['sector_name'] = sector['sector_name']
        features['lat'] = sector['lat']
        features['lng'] = sector['lng']
        features['lat_range'] = sector['lat_range']
        features['lng_range'] = sector['lng_range']
        features['base_traffic'] = sector['base_traffic']
        features['_data_quality'] = {
            'live_pct': 0.0,
            'inferred_pct': 100.0,
            'flight_count': 0,
            'with_live_tracking': 0,
            'telemetry_completeness': 0.0,
            'quality_grade': 'simulated',
        }
        return features


def _trend_direction_label(trend):
    if trend > 0.1:
        return 'rising_fast'
    if trend > 0.03:
        return 'rising'
    if trend < -0.1:
        return 'falling_fast'
    if trend < -0.03:
        return 'falling'
    return 'stable'


@congestion_bp.route('/api/congestion/predict')
def predict_congestion():
    if _predictor is None or not _predictor.is_trained:
        return jsonify({'error': 'Model not loaded'}), 503

    try:
        from routes.flights import get_cached_flights
        live_flights = get_cached_flights()
    except Exception:
        live_flights = None

    sector_features = [_build_sector_features(s, live_flights) for s in SECTORS]
    predictions = _predictor.predict_all_sectors(sector_features)

    for i, pred in enumerate(predictions):
        sector_id = pred.get('sector_id', '')
        features = sector_features[i]

        if _temporal_manager:
            _temporal_manager.record_prediction(
                sector_id, pred['severity'], features
            )
            temporal_ctx = _temporal_manager.get_temporal_features(sector_id)
            trend_5m = temporal_ctx.get('trend_5m', 0.0)
            trend_15m = temporal_ctx.get('trend_15m', 0.0)
            pred['temporal_context'] = {
                'trend_5m': trend_5m,
                'trend_15m': trend_15m,
                'trend_direction': _trend_direction_label(trend_5m),
                'rolling_avg_15m': temporal_ctx.get('rolling_avg_15m', 0.0),
                'peak_severity_1h': temporal_ctx.get('peak_severity_1h', 0.0),
                'volatility_15m': temporal_ctx.get('volatility_15m', 0.0),
                'acceleration': temporal_ctx.get('acceleration', 0.0),
                'wave_phase': temporal_ctx.get('congestion_wave_phase', 'unknown'),
                'history_length': temporal_ctx.get('history_length', 0),
            }
        else:
            pred['temporal_context'] = {
                'trend_5m': 0.0,
                'trend_15m': 0.0,
                'trend_direction': 'stable',
                'rolling_avg_15m': 0.0,
                'peak_severity_1h': 0.0,
                'volatility_15m': 0.0,
                'acceleration': 0.0,
                'wave_phase': 'unknown',
                'history_length': 0,
            }

        pred['data_quality'] = features.get('_data_quality', {})

    avg_severity = sum(p['severity'] for p in predictions) / len(predictions)
    critical_count = sum(1 for p in predictions if p['severity'] >= 3.5)
    high_confidence = sum(1 for p in predictions if p['confidence'] >= 0.7)

    return jsonify({
        'predictions': predictions,
        'global_stats': {
            'avg_severity': round(avg_severity, 2),
            'critical_sectors': critical_count,
            'total_sectors': len(predictions),
            'high_confidence_count': high_confidence,
            'model_confidence': round(
                sum(p['confidence'] for p in predictions) / len(predictions), 2),
            'system_status': 'nominal' if critical_count == 0 else (
                'elevated' if critical_count <= 2 else 'critical'),
        },
        'model_info': {
            'type': 'Stacked Ensemble (RF + GBR + Ridge -> Meta-GBR)',
            'architecture': {
                'base_models': [
                    'RandomForest (200 trees, depth=16)',
                    'GradientBoosting (300 est, depth=6, lr=0.08)',
                    'Ridge (alpha=1.0)',
                ],
                'meta_learner': 'GradientBoosting (50 est, depth=4)',
                'stacking': '5-fold cross-validated out-of-fold predictions',
            },
            'n_features': 22,
            'feature_list': [
                'hour', 'hour_sin', 'hour_cos', 'day_of_week',
                'traffic_count', 'traffic_density',
                'weather_severity', 'runway_count', 'capacity_pct',
                'recent_disruptions', 'is_hub', 'geopolitical_risk',
                'wind_speed', 'visibility',
                'speed_variance', 'heading_entropy',
                'altitude_layer_saturation', 'arrival_vs_departure_ratio',
                'trend_5m', 'trend_15m',
                'rolling_severity_15m', 'peak_severity_1h',
            ],
            'r2_score': _predictor.metrics.get('r2_score', 'N/A'),
            'mae': _predictor.metrics.get('mae', 'N/A'),
            'residual_std': _predictor.metrics.get('residual_std', 'N/A'),
            'base_model_metrics': _predictor.metrics.get('base_models', {}),
        },
        'data_source': 'AviationStack Real-Time API' if live_flights else 'Simulated (Demand-Curve)',
        'timestamp': datetime.now().isoformat(),
    })


@congestion_bp.route('/api/congestion/predict/sector', methods=['POST'])
def predict_sector():
    if _predictor is None or not _predictor.is_trained:
        return jsonify({'error': 'Model not loaded'}), 503

    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    features = {}
    hour = float(data.get('hour', datetime.now().hour))
    features['hour'] = hour
    features['hour_sin'] = round(math.sin(2 * math.pi * hour / 24.0), 6)
    features['hour_cos'] = round(math.cos(2 * math.pi * hour / 24.0), 6)
    features['day_of_week'] = float(data.get('day_of_week', datetime.now().weekday()))

    features['traffic_count'] = float(data.get('aircraft_count',
                                      data.get('traffic_count', 50)))
    features['weather_severity'] = float(data.get('weather_severity', 0))

    avg_speed = float(data.get('avg_speed', 450))
    avg_altitude = float(data.get('avg_altitude', 35000))
    sector_size = float(data.get('sector_size', 150))

    features['wind_speed'] = max(2.0, min(50.0, float(data.get('wind_speed',
        max(5.0, (500 - avg_speed) / 5.0)))))
    features['visibility'] = max(1.0, min(10.0, float(data.get('visibility',
        avg_altitude / 5000.0))))
    features['capacity_pct'] = max(0.0, min(100.0, float(data.get('capacity_pct',
        features['traffic_count'] / max(sector_size, 1) * 100.0))))

    features['traffic_density'] = float(data.get('traffic_density',
        features['traffic_count'] / max(sector_size, 1)))
    features['speed_variance'] = float(data.get('speed_variance', 20.0))
    features['heading_entropy'] = float(data.get('heading_entropy', 0.5))
    features['altitude_layer_saturation'] = float(data.get('altitude_layer_saturation', 0.3))
    features['arrival_vs_departure_ratio'] = float(data.get('arrival_vs_departure_ratio', 0.5))

    for key in ('runway_count', 'recent_disruptions', 'is_hub', 'geopolitical_risk'):
        if key in data:
            features[key] = float(data[key])

    features['trend_5m'] = float(data.get('trend_5m', 0.0))
    features['trend_15m'] = float(data.get('trend_15m', 0.0))
    features['rolling_severity_15m'] = float(data.get('rolling_severity_15m', 0.0))
    features['peak_severity_1h'] = float(data.get('peak_severity_1h', 0.0))

    prediction = _predictor.predict(features)
    return jsonify(prediction)


@congestion_bp.route('/api/congestion/history')
def congestion_history():
    if _temporal_manager is None:
        return jsonify({'error': 'Temporal state not initialized'}), 503

    sector_id = request.args.get('sector_id')
    window = float(request.args.get('window_minutes', 60))

    if sector_id:
        history = _temporal_manager.get_sector_history(sector_id, window)
        return jsonify(history)
    else:
        all_histories = _temporal_manager.get_all_histories(window)
        return jsonify({
            'sectors': all_histories,
            'total_sectors': len(all_histories),
        })
