"""Airspace intelligence and risk assessment API route."""

from flask import Blueprint, jsonify

airspace_bp = Blueprint('airspace', __name__)

RESTRICTED_ZONES = [
    {'id': 'me-conflict-1', 'name': 'Middle East Conflict Zone Alpha', 'type': 'conflict',
     'severity': 5, 'polygon': [[34,33],[34,37],[30,37],[29,35],[31,33]],
     'advisory': 'Reroute all traffic via Turkish or Egyptian FIRs', 'active': True},
    {'id': 'me-conflict-2', 'name': 'Arabian Gulf Restricted', 'type': 'restricted',
     'severity': 4, 'polygon': [[28,48],[28,55],[24,56],[23,51],[25,48]],
     'advisory': 'Request alternate routing via Pakistan FIR or Oman', 'active': True},
    {'id': 'dxb-tmz', 'name': 'DXB Terminal Zone', 'type': 'temporary',
     'severity': 5, 'polygon': [[26,54.5],[26,56.2],[24.5,56.2],[24.5,54.5]],
     'advisory': 'DXB inbounds rerouted to SHJ/AUH', 'active': True},
]

WEATHER_ZONES = [
    {'id': 'us-ne', 'name': 'US Northeast Blizzard', 'type': 'blizzard', 'severity': 4,
     'polygon': [[44,-76],[44,-70],[40,-70],[38,-74],[39,-76]],
     'wind_speed': 45, 'visibility': 0.5},
    {'id': 'arabian-dust', 'name': 'Arabian Dust Storm', 'type': 'sandstorm', 'severity': 3,
     'polygon': [[26,52],[26,57],[22,58],[21,54],[23,52]],
     'wind_speed': 35, 'visibility': 2},
    {'id': 'scs-storm', 'name': 'South China Sea Storm', 'type': 'storm', 'severity': 3,
     'polygon': [[18,112],[20,117],[15,118],[12,114]],
     'wind_speed': 40, 'visibility': 3},
]

NOTAMS = [
    {'id': 'NOTAM-001', 'airport': 'DXB', 'title': 'Airport Operations Suspended',
     'severity': 'critical', 'description': '95% cancellation rate. Divert to SHJ or AUH.', 'active': True},
    {'id': 'NOTAM-002', 'airport': 'BAH', 'title': 'Reduced Operations',
     'severity': 'critical', 'description': 'Disruption index 4.6. 92% cancellation rate.', 'active': True},
    {'id': 'NOTAM-003', 'airport': 'TLV', 'title': 'Elevated Security',
     'severity': 'warning', 'description': 'Additional 60-90 min delays on departures.', 'active': True},
    {'id': 'NOTAM-004', 'airport': 'SZX', 'title': 'Congestion Advisory',
     'severity': 'warning', 'description': 'Delays exceeding 180 min. Ground delay program active.', 'active': True},
    {'id': 'NOTAM-005', 'airport': 'JFK', 'title': 'Winter Weather Advisory',
     'severity': 'info', 'description': 'Blizzard conditions. De-icing required.', 'active': True},
]


def _compute_risk_score(zone):
    """Compute composite risk score for a restricted zone."""
    base = zone['severity'] * 15
    if zone['type'] == 'conflict':
        base += 20
    elif zone['type'] == 'temporary':
        base += 10
    return min(100, base)


@airspace_bp.route('/api/airspace/risks')
def get_airspace_risks():
    zones_with_risk = []
    for z in RESTRICTED_ZONES:
        zones_with_risk.append({**z, 'risk_score': _compute_risk_score(z)})
    
    return jsonify({
        'restricted_zones': zones_with_risk,
        'weather_zones': WEATHER_ZONES,
        'notams': NOTAMS,
        'summary': {
            'active_restrictions': len([z for z in RESTRICTED_ZONES if z['active']]),
            'weather_advisories': len(WEATHER_ZONES),
            'active_notams': len([n for n in NOTAMS if n['active']]),
            'overall_risk': 'HIGH',
            'primary_risks': ['DXB outage', 'ME geopolitical', 'SZX/CAN congestion']
        }
    })
