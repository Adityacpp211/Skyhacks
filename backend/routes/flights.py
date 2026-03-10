"""Flight simulation and API route."""

import random
import math
from flask import Blueprint, jsonify

flights_bp = Blueprint('flights', __name__)

# Airport data
AIRPORTS = {
    'DXB': {'name': 'Dubai International', 'lat': 25.2532, 'lng': 55.3657, 'status': 'critical'},
    'SZX': {'name': 'Shenzhen Bao\'an', 'lat': 22.6393, 'lng': 113.8107, 'status': 'severe'},
    'CAN': {'name': 'Guangzhou Baiyun', 'lat': 23.3924, 'lng': 113.2988, 'status': 'severe'},
    'BOM': {'name': 'Chhatrapati Shivaji', 'lat': 19.0896, 'lng': 72.8656, 'status': 'normal'},
    'DEL': {'name': 'Indira Gandhi', 'lat': 28.5562, 'lng': 77.1000, 'status': 'normal'},
    'TLV': {'name': 'Ben Gurion', 'lat': 32.0114, 'lng': 34.8867, 'status': 'elevated'},
    'AUH': {'name': 'Abu Dhabi', 'lat': 24.4330, 'lng': 54.6511, 'status': 'elevated'},
    'BAH': {'name': 'Bahrain', 'lat': 26.2708, 'lng': 50.6336, 'status': 'critical'},
    'LHR': {'name': 'Heathrow', 'lat': 51.4700, 'lng': -0.4543, 'status': 'normal'},
    'SIN': {'name': 'Changi', 'lat': 1.3644, 'lng': 103.9915, 'status': 'normal'},
    'HKG': {'name': 'Hong Kong', 'lat': 22.3080, 'lng': 113.9185, 'status': 'moderate'},
    'JFK': {'name': 'JFK', 'lat': 40.6413, 'lng': -73.7781, 'status': 'moderate'},
    'FRA': {'name': 'Frankfurt', 'lat': 50.0379, 'lng': 8.5622, 'status': 'normal'},
    'DOH': {'name': 'Hamad', 'lat': 25.2731, 'lng': 51.6081, 'status': 'elevated'},
    'MCT': {'name': 'Muscat', 'lat': 23.5933, 'lng': 58.2844, 'status': 'normal'},
    'IST': {'name': 'Istanbul', 'lat': 41.2753, 'lng': 28.7519, 'status': 'normal'},
    'BKK': {'name': 'Suvarnabhumi', 'lat': 13.6900, 'lng': 100.7501, 'status': 'normal'},
    'ICN': {'name': 'Incheon', 'lat': 37.4602, 'lng': 126.4407, 'status': 'normal'},
}

AIRLINES = ['Emirates', 'Qatar Airways', 'Etihad', 'Air India', 'IndiGo',
            'British Airways', 'Lufthansa', 'Cathay Pacific', 'Singapore Airlines',
            'Turkish Airlines', 'ANA', 'Korean Air', 'American Airlines']

AIRCRAFT = ['B777-300ER', 'B787-9', 'A380-800', 'A350-900', 'A320neo', 'B737-800']

# Stored flights
_flights = []


def _init_flights(count=85):
    """Generate initial fleet of flights."""
    global _flights
    _flights = []
    codes = list(AIRPORTS.keys())
    
    for i in range(count):
        origin = random.choice(codes)
        dest = random.choice([c for c in codes if c != origin])
        progress = random.uniform(0.05, 0.95)
        
        o = AIRPORTS[origin]
        d = AIRPORTS[dest]
        lat = o['lat'] + (d['lat'] - o['lat']) * progress + random.uniform(-0.5, 0.5)
        lng = o['lng'] + (d['lng'] - o['lng']) * progress + random.uniform(-0.5, 0.5)
        
        status = random.choices(
            ['enroute', 'enroute', 'enroute', 'landing', 'takeoff', 'holding', 'diverted'],
            weights=[40, 30, 20, 5, 3, 1, 1]
        )[0]
        if dest == 'DXB' and progress > 0.7:
            status = 'holding'
        
        alt = {'enroute': random.randint(28000, 42000), 'landing': random.randint(2000, 10000),
               'takeoff': random.randint(1000, 8000), 'holding': random.randint(8000, 15000),
               'diverted': random.randint(20000, 35000)}
        
        _flights.append({
            'id': i,
            'callsign': f"{random.choice(['EK','QR','EY','AI','BA','LH','CX','SQ','TK','AA'])}{random.randint(100,999)}",
            'airline': random.choice(AIRLINES),
            'aircraft': random.choice(AIRCRAFT),
            'origin': origin, 'destination': dest,
            'lat': lat, 'lng': lng,
            'altitude': alt.get(status, 35000),
            'speed': random.randint(380, 560) if status == 'enroute' else random.randint(140, 300),
            'heading': random.uniform(0, 360),
            'status': status,
            'progress': progress,
            'fuel_remaining': random.randint(20, 95),
        })
    return _flights


def _update_flights():
    """Update flight positions."""
    for f in _flights:
        if f['status'] == 'enroute':
            o = AIRPORTS.get(f['origin'], {})
            d = AIRPORTS.get(f['destination'], {})
            if o and d:
                f['progress'] = min(f['progress'] + random.uniform(0.001, 0.004), 0.99)
                f['lat'] = o['lat'] + (d['lat'] - o['lat']) * f['progress']
                f['lng'] = o['lng'] + (d['lng'] - o['lng']) * f['progress']
        elif f['status'] == 'holding':
            f['lat'] += random.uniform(-0.02, 0.02)
            f['lng'] += random.uniform(-0.02, 0.02)
        f['speed'] += random.randint(-5, 5)
        f['altitude'] += random.randint(-100, 100)


# Init on module load
_init_flights()


@flights_bp.route('/api/flights')
def get_flights():
    _update_flights()
    return jsonify({
        'flights': _flights,
        'count': len(_flights),
        'airports': {code: info for code, info in AIRPORTS.items()}
    })


@flights_bp.route('/api/flights/stats')
def get_flight_stats():
    stats = {
        'total': len(_flights),
        'enroute': len([f for f in _flights if f['status'] == 'enroute']),
        'landing': len([f for f in _flights if f['status'] == 'landing']),
        'holding': len([f for f in _flights if f['status'] == 'holding']),
        'diverted': len([f for f in _flights if f['status'] == 'diverted']),
        'takeoff': len([f for f in _flights if f['status'] == 'takeoff']),
    }
    return jsonify(stats)
