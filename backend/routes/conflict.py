import math
import hashlib
import numpy as np
from datetime import datetime
from flask import Blueprint, jsonify

conflict_bp = Blueprint('conflict', __name__)

_congestion_predictor = None
_health_predictor = None

def set_predictors(congestion_pred, health_pred=None):
    global _congestion_predictor, _health_predictor
    _congestion_predictor = congestion_pred
    _health_predictor = health_pred

# Standard ATM constraints
DEFAULT_PROX_NM = 50.0
DEFAULT_ALT_FT = 2000

def _haversine_nm(lat1, lng1, lat2, lng2):
    R = 3440.065
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlng / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def _project_position(lat, lng, speed_kts, heading_deg, minutes):
    if speed_kts <= 0 or heading_deg is None:
        return lat, lng
    dist_nm = (speed_kts / 60.0) * minutes
    lat_change = (dist_nm * math.cos(math.radians(heading_deg))) / 60.0
    lng_change = (dist_nm * math.sin(math.radians(heading_deg))) / (60.0 * max(0.1, math.cos(math.radians(lat))))
    return lat + lat_change, lng + lng_change

def _get_health_risk(flight, is_long_haul):
    if not _health_predictor or not _health_predictor.is_trained:
        return {'risk_score': 0, 'risk_label': 'low'}
    
    hex_hash = hashlib.md5(flight['callsign'].encode()).hexdigest()
    seed = int(hex_hash[:8], 16)
    np_rs = np.random.RandomState(seed)
    
    age_years = np_rs.uniform(1, 26)
    total_hours = age_years * np_rs.uniform(2000, 4000)
    
    # Simulate a critical failing asset twin randomly ~5% of flights
    if np_rs.uniform(0, 1) < 0.05:
        features = {
            'total_flight_hours': 50000, 'aircraft_age_years': 25,
            'days_since_maintenance': 300, 'engine_temp_celsius': 1050,
            'engine_vibration_mm_s': 2.5, 'oil_pressure_psi': 25,
            'n1_speed_pct': 90, 'hydraulic_pressure_psi': 2500,
            'hydraulic_fluid_pct': 70, 'electrical_voltage': 105,
            'electrical_load_pct': 90, 'is_long_haul': is_long_haul,
            'is_hot_climate': 1
        }
    else:
        features = {
            'total_flight_hours': total_hours, 'aircraft_age_years': age_years,
            'days_since_maintenance': np_rs.uniform(10, 100), 'engine_temp_celsius': 850,
            'engine_vibration_mm_s': 0.8, 'oil_pressure_psi': 40,
            'n1_speed_pct': 85, 'hydraulic_pressure_psi': 3000,
            'hydraulic_fluid_pct': 95, 'electrical_voltage': 115,
            'electrical_load_pct': 60, 'is_long_haul': is_long_haul,
            'is_hot_climate': 0
        }
        
    pred = _health_predictor.predict(features)
    return pred

def _build_spatial_buckets(flights, degree_size=10.0):
    buckets = {}
    for f in flights:
        lat, lng = f.get('lat'), f.get('lng')
        if lat is None or lng is None:
            continue
        grid_lat = int(lat // degree_size)
        grid_lng = int(lng // degree_size)
        key = (grid_lat, grid_lng)
        if key not in buckets:
            buckets[key] = []
        buckets[key].append(f)
    return buckets

def _detect_4d_conflicts(flights, avg_sector_severity=0.0):
    conflicts = []
    enroute = [f for f in flights if f.get('status') == 'enroute'
               and f.get('lat') is not None and f.get('lng') is not None]

    degree_size = 10.0
    buckets = _build_spatial_buckets(enroute, degree_size)
    
    # Dynamic ATM-X Safety Buffers
    req_dist_nm = DEFAULT_PROX_NM
    req_alt_ft = DEFAULT_ALT_FT
    if avg_sector_severity > 4.0:
        req_dist_nm = 75.0
        req_alt_ft = 3000

    time_horizons = [0, 5, 10, 15]

    for (glat, glng), primary_flights in buckets.items():
        adjacent_flights = []
        for dlat in [-1, 0, 1]:
            for dlng in [-1, 0, 1]:
                adjacent_flights.extend(buckets.get((glat + dlat, glng + dlng), []))
                
        for a in primary_flights:
            for b in adjacent_flights:
                if a['callsign'] >= b['callsign']:
                    continue
                
                alt_sep = abs((a.get('altitude') or 0) - (b.get('altitude') or 0))
                if alt_sep >= req_alt_ft:
                    continue
                
                found_conflict = False
                for t in time_horizons:
                    a_lat, a_lng = _project_position(a['lat'], a['lng'], a.get('speed', 0), a.get('heading'), t)
                    b_lat, b_lng = _project_position(b['lat'], b['lng'], b.get('speed', 0), b.get('heading'), t)
                    
                    dist_nm = _haversine_nm(a_lat, a_lng, b_lat, b_lng)
                    
                    if dist_nm < req_dist_nm:
                        severity = 'critical' if dist_nm < (req_dist_nm * 0.3) else 'high' if dist_nm < (req_dist_nm * 0.6) else 'medium'
                        
                        a_is_long = 1 if a.get('speed', 0) > 400 else 0
                        b_is_long = 1 if b.get('speed', 0) > 400 else 0
                        
                        a_health = _get_health_risk(a, a_is_long)
                        b_health = _get_health_risk(b, b_is_long)
                        
                        conflicts.append({
                            'type': 'predictive_4d' if t > 0 else 'proximity',
                            'flight_a': a['callsign'],
                            'flight_b': b['callsign'],
                            'flight_a_health_risk': round(a_health['risk_score'], 1),
                            'flight_b_health_risk': round(b_health['risk_score'], 1),
                            'time_to_conflict_min': t,
                            'distance_nm': round(dist_nm, 1),
                            'altitude_separation_ft': round(alt_sep),
                            'lat': round((a_lat + b_lat) / 2, 4),
                            'lng': round((a_lng + b_lng) / 2, 4),
                            'severity': ('predictive_' + severity) if t > 0 else severity,
                        })
                        found_conflict = True
                        break

    return conflicts

def _resolve_conflict(conflict, sector_severity):
    resolutions = []
    sev_str = conflict['severity']
    t = conflict.get('time_to_conflict_min', 0)
    
    is_predictive = sev_str.startswith('predictive_')
    base_sev = sev_str.replace('predictive_', '')
    
    dist = conflict['distance_nm']
    a_risk = conflict.get('flight_a_health_risk', 0)
    b_risk = conflict.get('flight_b_health_risk', 0)
    flight_a = conflict['flight_a']
    flight_b = conflict['flight_b']
    
    priority_flight = None
    diverting_flight = flight_b
    
    if a_risk > 60 and a_risk > b_risk + 20:
        priority_flight = flight_a
        diverting_flight = flight_b
    elif b_risk > 60 and b_risk > a_risk + 20:
        priority_flight = flight_b
        diverting_flight = flight_a

    if priority_flight:
        resolutions.append({
            'action': 'HEALTH PRIORITY RIGHT-OF-WAY',
            'detail': f"Flight {priority_flight} has high mechanical risk ({max(a_risk, b_risk):.1f}%). Granted absolute priority. Directing {diverting_flight} to maneuver.",
            'priority': 'urgent',
            'type': 'health_override'
        })
        
    time_ctx = f"Predicted in {t} mins: " if is_predictive else "IMMEDIATE: "

    if base_sev == 'critical':
        resolutions.append({
            'action': 'ALTITUDE DIVERGENCE',
            'detail': f"{time_ctx}Direct {diverting_flight} to climb/descend 2000ft. Projected separation: {dist} NM.",
            'priority': 'urgent' if not is_predictive else 'high',
            'type': 'altitude',
        })
        if not priority_flight:
            resolutions.append({
                'action': 'SPEED INTERVENTION',
                'detail': f"{time_ctx}Reduce speed of {flight_a} by 30 kts to increase spacing.",
                'priority': 'urgent' if not is_predictive else 'high',
                'type': 'speed',
            })
    elif base_sev == 'high':
        resolutions.append({
            'action': 'VECTOR DIVERGENCE',
            'detail': f"{time_ctx}Assign {diverting_flight} heading change 30 degrees right for 5 min.",
            'priority': 'high' if not is_predictive else 'advisory',
            'type': 'heading',
        })
    else:
        resolutions.append({
            'action': 'MONITORING',
            'detail': f"Track convergence of {flight_a} and {flight_b}. {time_ctx} separation: {dist} NM.",
            'priority': 'advisory',
            'type': 'monitor',
        })

    if sector_severity and sector_severity > 3.5:
        resolutions.append({
            'action': 'DYNAMIC SEPARATION ENFORCEMENT',
            'detail': f"Sector congestion severity {sector_severity:.1f}. Required safety minimums expanded to 75NM / 3000ft.",
            'priority': 'high',
            'type': 'safety_buffer',
        })
        resolutions.append({
            'action': 'SECTOR FLOW CONTROL',
            'detail': f"Recommend holding pattern or reroute for lower-priority traffic.",
            'priority': 'high',
            'type': 'flow',
        })

    return resolutions

def _build_twin_state(flights, conflicts, sector_predictions):
    sectors = []
    for sp in (sector_predictions or []):
        sectors.append({
            'sector_id': sp.get('sector_id', ''),
            'sector_name': sp.get('sector_name', ''),
            'severity': sp.get('severity', 0),
            'severity_label': sp.get('severity_label', 'Low'),
            'traffic_count': sp.get('traffic_count', 0),
            'confidence': sp.get('confidence', 0),
        })

    return {
        'timestamp': datetime.now().isoformat(),
        'total_flights': len(flights),
        'enroute_flights': len([f for f in flights if f.get('status') == 'enroute']),
        'sectors': sectors,
        'conflict_count': len(conflicts),
        'predictive_conflicts': len([c for c in conflicts if c.get('time_to_conflict_min', 0) > 0]),
        'critical_conflicts': len([c for c in conflicts if 'critical' in c['severity']]),
        'health_override_events': len([c for c in conflicts if c.get('flight_a_health_risk', 0) > 60 or c.get('flight_b_health_risk', 0) > 60])
    }


@conflict_bp.route('/api/conflict/scan')
def scan_conflicts():
    from routes.flights import get_cached_flights
    from routes.congestion import SECTORS, _build_sector_features

    flights = get_cached_flights()
    if not flights:
        return jsonify({'error': 'No flight data available'}), 503

    sector_predictions = []
    sector_severity_map = {}
    if _congestion_predictor and _congestion_predictor.is_trained:
        for sector in SECTORS:
            features = _build_sector_features(sector, flights)
            pred = _congestion_predictor.predict(features)
            pred['sector_id'] = sector['sector_id']
            pred['sector_name'] = sector['sector_name']
            pred['traffic_count'] = features['traffic_count']
            sector_predictions.append(pred)
            sector_severity_map[sector['sector_id']] = pred.get('severity', 0)

    avg_sector_sev = (sum(sector_severity_map.values()) / len(sector_severity_map)
                      if sector_severity_map else 0)

    # Replaced classic proximity scan with 4D predictive scan
    proximity_conflicts = _detect_4d_conflicts(flights, avg_sector_sev)

    congestion_conflicts = []
    for sp in sector_predictions:
        if sp.get('severity', 0) >= 4.0:
            congestion_conflicts.append({
                'type': 'congestion',
                'sector': sp['sector_name'],
                'sector_id': sp['sector_id'],
                'severity': 'critical' if sp['severity'] >= 4.5 else 'high',
                'congestion_score': round(sp['severity'], 2),
                'traffic_count': sp.get('traffic_count', 0),
                'lat': None,
                'lng': None,
            })

    all_conflicts = proximity_conflicts + congestion_conflicts

    resolved = []
    for conflict in all_conflicts:
        resolutions = _resolve_conflict(conflict, avg_sector_sev)
        resolved.append({
            **conflict,
            'resolutions': resolutions,
        })

    twin_state = _build_twin_state(flights, all_conflicts, sector_predictions)

    sev_order = {'critical': 0, 'predictive_critical': 1, 'high': 2, 'predictive_high': 3, 'medium': 4, 'predictive_medium': 5}
    resolved.sort(key=lambda c: sev_order.get(c['severity'], 9))

    return jsonify({
        'digital_twin': twin_state,
        'conflicts': resolved,
        'summary': {
            'total_conflicts': len(resolved),
            'proximity_4d_conflicts': len(proximity_conflicts),
            'congestion_conflicts': len(congestion_conflicts),
            'critical': len([c for c in resolved if 'critical' in c['severity']]),
            'predictive_alerts': twin_state['predictive_conflicts'],
            'health_fusion_events': twin_state['health_override_events'],
            'resolutions_generated': sum(len(c['resolutions']) for c in resolved),
        },
        'source': 'ATM-X Digital Twin Engine v3.0 (4D, Health-Fused, Spatially Indexed)',
    })
