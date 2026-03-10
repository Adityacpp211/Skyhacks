"""Aircraft health prediction API route — uses trained ML model."""

import random
from flask import Blueprint, jsonify

health_bp = Blueprint('health', __name__)

_predictor = None

FLEET = [
    {'registration': 'A6-EUA', 'aircraft_type': 'A380-800', 'airline': 'Emirates',
     'total_flight_hours': 42000, 'aircraft_age_years': 8, 'days_since_maintenance': 15,
     'is_long_haul': 1, 'is_hot_climate': 1},
    {'registration': 'A6-EVC', 'aircraft_type': 'B777-300ER', 'airline': 'Emirates',
     'total_flight_hours': 28000, 'aircraft_age_years': 5, 'days_since_maintenance': 10,
     'is_long_haul': 1, 'is_hot_climate': 1},
    {'registration': 'A7-BCA', 'aircraft_type': 'B787-9', 'airline': 'Qatar Airways',
     'total_flight_hours': 18000, 'aircraft_age_years': 3, 'days_since_maintenance': 5,
     'is_long_haul': 1, 'is_hot_climate': 1},
    {'registration': 'A6-BLA', 'aircraft_type': 'B787-9', 'airline': 'Etihad',
     'total_flight_hours': 22000, 'aircraft_age_years': 4, 'days_since_maintenance': 12,
     'is_long_haul': 1, 'is_hot_climate': 1},
    {'registration': 'VT-ANK', 'aircraft_type': 'B787-9', 'airline': 'Air India',
     'total_flight_hours': 32000, 'aircraft_age_years': 6, 'days_since_maintenance': 8,
     'is_long_haul': 1, 'is_hot_climate': 0},
    {'registration': 'VT-ITE', 'aircraft_type': 'A320neo', 'airline': 'IndiGo',
     'total_flight_hours': 12000, 'aircraft_age_years': 2, 'days_since_maintenance': 2,
     'is_long_haul': 0, 'is_hot_climate': 0},
    {'registration': 'G-XWBA', 'aircraft_type': 'A350-900', 'airline': 'British Airways',
     'total_flight_hours': 16000, 'aircraft_age_years': 3, 'days_since_maintenance': 6,
     'is_long_haul': 1, 'is_hot_climate': 0},
    {'registration': 'D-AIXA', 'aircraft_type': 'A350-900', 'airline': 'Lufthansa',
     'total_flight_hours': 20000, 'aircraft_age_years': 4, 'days_since_maintenance': 11,
     'is_long_haul': 1, 'is_hot_climate': 0},
    {'registration': 'B-HNP', 'aircraft_type': 'B777-300ER', 'airline': 'Cathay Pacific',
     'total_flight_hours': 38000, 'aircraft_age_years': 7, 'days_since_maintenance': 16,
     'is_long_haul': 1, 'is_hot_climate': 0},
    {'registration': '9V-SMA', 'aircraft_type': 'A350-900', 'airline': 'Singapore Airlines',
     'total_flight_hours': 11000, 'aircraft_age_years': 2, 'days_since_maintenance': 1,
     'is_long_haul': 1, 'is_hot_climate': 1},
    {'registration': 'N783AN', 'aircraft_type': 'B777-300ER', 'airline': 'American Airlines',
     'total_flight_hours': 45000, 'aircraft_age_years': 9, 'days_since_maintenance': 20,
     'is_long_haul': 1, 'is_hot_climate': 0},
    {'registration': 'TC-JJL', 'aircraft_type': 'B777-300ER', 'airline': 'Turkish Airlines',
     'total_flight_hours': 33000, 'aircraft_age_years': 6, 'days_since_maintenance': 13,
     'is_long_haul': 1, 'is_hot_climate': 0},
    {'registration': 'JA891A', 'aircraft_type': 'B787-9', 'airline': 'ANA',
     'total_flight_hours': 15000, 'aircraft_age_years': 3, 'days_since_maintenance': 4,
     'is_long_haul': 1, 'is_hot_climate': 0},
    {'registration': 'HL7614', 'aircraft_type': 'A380-800', 'airline': 'Korean Air',
     'total_flight_hours': 52000, 'aircraft_age_years': 10, 'days_since_maintenance': 18,
     'is_long_haul': 1, 'is_hot_climate': 0},
    {'registration': 'VH-OQA', 'aircraft_type': 'A380-800', 'airline': 'Qantas',
     'total_flight_hours': 55000, 'aircraft_age_years': 11, 'days_since_maintenance': 22,
     'is_long_haul': 1, 'is_hot_climate': 0},
]


def set_predictor(predictor):
    global _predictor
    _predictor = predictor


def _add_sensor_telemetry(aircraft):
    """Add simulated real-time sensor readings to aircraft data."""
    age = aircraft['aircraft_age_years']
    hours = aircraft['total_flight_hours']
    is_hot = aircraft['is_hot_climate']
    
    return {
        **aircraft,
        'engine_temp_celsius': round(900 + age * 5 + is_hot * 30 + random.gauss(0, 20), 1),
        'engine_vibration_mm_s': round(max(0.1, 0.5 + age * 0.08 + random.gauss(0, 0.15)), 3),
        'oil_pressure_psi': round(max(25, 48 - age * 0.8 + random.gauss(0, 3)), 1),
        'n1_speed_pct': round(max(80, min(100, 93 - age * 0.3 + random.gauss(0, 1.5))), 1),
        'hydraulic_pressure_psi': round(max(2500, 3000 - age * 15 + random.gauss(0, 40)), 1),
        'hydraulic_fluid_pct': round(max(70, min(100, 95 - aircraft['days_since_maintenance'] * 0.05 + random.gauss(0, 2))), 1),
        'electrical_voltage': round(max(108, min(120, 115 + random.gauss(0, 1.5))), 1),
        'electrical_load_pct': round(max(30, min(95, 60 + aircraft['is_long_haul'] * 10 + random.gauss(0, 8))), 1),
    }


@health_bp.route('/api/health')
def get_fleet_health():
    if _predictor is None or not _predictor.is_trained:
        return jsonify({'error': 'Model not loaded'}), 503
    
    # Add sensor telemetry and predict
    fleet_with_sensors = [_add_sensor_telemetry(a) for a in FLEET]
    predictions = _predictor.predict_fleet(fleet_with_sensors)
    
    # Fleet summary
    total = len(predictions)
    avg_health = sum(p['overall_health'] for p in predictions) / total
    healthy = sum(1 for p in predictions if p['overall_health'] >= 90)
    caution = sum(1 for p in predictions if 75 <= p['overall_health'] < 90)
    warning = sum(1 for p in predictions if p['overall_health'] < 75)
    
    # Add sensor data to predictions for display
    for pred, sensors in zip(predictions, fleet_with_sensors):
        pred['sensor_data'] = {
            'engine_temp': sensors['engine_temp_celsius'],
            'vibration': sensors['engine_vibration_mm_s'],
            'oil_pressure': sensors['oil_pressure_psi'],
            'hydraulic_pressure': sensors['hydraulic_pressure_psi'],
            'hydraulic_fluid': sensors['hydraulic_fluid_pct'],
            'voltage': sensors['electrical_voltage'],
            'load_pct': sensors['electrical_load_pct'],
        }
    
    return jsonify({
        'fleet': predictions,
        'summary': {
            'total': total,
            'avg_health': round(avg_health, 1),
            'healthy': healthy,
            'caution': caution,
            'warning': warning
        },
        'model_info': {
            'risk_model': 'GradientBoostingRegressor',
            'fault_model': 'GradientBoostingClassifier',
            'metrics': _predictor.metrics.get('risk_model', {})
        }
    })


@health_bp.route('/api/health/<registration>')
def get_aircraft_health(registration):
    if _predictor is None:
        return jsonify({'error': 'Model not loaded'}), 503
    
    aircraft = next((a for a in FLEET if a['registration'] == registration), None)
    if not aircraft:
        return jsonify({'error': f'Aircraft {registration} not found'}), 404
    
    with_sensors = _add_sensor_telemetry(aircraft)
    prediction = _predictor.predict(with_sensors)
    prediction['registration'] = registration
    prediction['aircraft_type'] = aircraft['aircraft_type']
    prediction['airline'] = aircraft['airline']
    prediction['sensor_data'] = {
        'engine_temp': with_sensors['engine_temp_celsius'],
        'vibration': with_sensors['engine_vibration_mm_s'],
        'oil_pressure': with_sensors['oil_pressure_psi'],
        'hydraulic_pressure': with_sensors['hydraulic_pressure_psi'],
        'hydraulic_fluid': with_sensors['hydraulic_fluid_pct'],
        'voltage': with_sensors['electrical_voltage'],
        'load_pct': with_sensors['electrical_load_pct'],
    }
    
    return jsonify(prediction)
