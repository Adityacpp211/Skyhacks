
import time
import requests
from flask import Blueprint, jsonify

flights_bp = Blueprint('flights', __name__)

AIRPORTS = {
    'DXB': {'name': 'Dubai International', 'lat': 25.2532, 'lng': 55.3657},
    'SZX': {'name': 'Shenzhen Bao\'an', 'lat': 22.6393, 'lng': 113.8107},
    'CAN': {'name': 'Guangzhou Baiyun', 'lat': 23.3924, 'lng': 113.2988},
    'BOM': {'name': 'Chhatrapati Shivaji', 'lat': 19.0896, 'lng': 72.8656},
    'DEL': {'name': 'Indira Gandhi', 'lat': 28.5562, 'lng': 77.1000},
    'TLV': {'name': 'Ben Gurion', 'lat': 32.0114, 'lng': 34.8867},
    'AUH': {'name': 'Abu Dhabi', 'lat': 24.4330, 'lng': 54.6511},
    'BAH': {'name': 'Bahrain', 'lat': 26.2708, 'lng': 50.6336},
    'LHR': {'name': 'Heathrow', 'lat': 51.4700, 'lng': -0.4543},
    'SIN': {'name': 'Changi', 'lat': 1.3644, 'lng': 103.9915},
    'HKG': {'name': 'Hong Kong', 'lat': 22.3080, 'lng': 113.9185},
    'JFK': {'name': 'JFK', 'lat': 40.6413, 'lng': -73.7781},
    'FRA': {'name': 'Frankfurt', 'lat': 50.0379, 'lng': 8.5622},
    'DOH': {'name': 'Hamad', 'lat': 25.2731, 'lng': 51.6081},
    'MCT': {'name': 'Muscat', 'lat': 23.5933, 'lng': 58.2844},
    'IST': {'name': 'Istanbul', 'lat': 41.2753, 'lng': 28.7519},
    'BKK': {'name': 'Suvarnabhumi', 'lat': 13.6900, 'lng': 100.7501},
    'ICN': {'name': 'Incheon', 'lat': 37.4602, 'lng': 126.4407},
    'SFO': {'name': 'San Francisco', 'lat': 37.6213, 'lng': -122.3790},
    'LAX': {'name': 'Los Angeles', 'lat': 33.9425, 'lng': -118.4081},
    'CDG': {'name': 'Charles de Gaulle', 'lat': 49.0097, 'lng': 2.5479},
    'NRT': {'name': 'Narita', 'lat': 35.7720, 'lng': 140.3929},
    'KUL': {'name': 'Kuala Lumpur', 'lat': 2.7456, 'lng': 101.7099},
    'BLR': {'name': 'Kempegowda', 'lat': 13.1979, 'lng': 77.7063},
}

_cache = {
    'flights': [],
    'last_fetch': 0,
    'stale': False,
    'error': None,
}


def _get_config():
    from config import (
        AVIATIONSTACK_API_KEY,
        AVIATIONSTACK_BASE_URL,
        FLIGHT_CACHE_TTL,
    )
    return AVIATIONSTACK_API_KEY, AVIATIONSTACK_BASE_URL, FLIGHT_CACHE_TTL


def _estimate_position(dep_iata, arr_iata, status):
    dep = AIRPORTS.get(dep_iata)
    arr = AIRPORTS.get(arr_iata)
    if not dep or not arr:
        return None, None

    status_progress = {
        'scheduled': 0.0,
        'active': 0.5,
        'landed': 1.0,
        'cancelled': 0.0,
        'incident': 0.5,
        'diverted': 0.6,
    }
    progress = status_progress.get(status, 0.5)

    lat = dep['lat'] + (arr['lat'] - dep['lat']) * progress
    lng = dep['lng'] + (arr['lng'] - dep['lng']) * progress
    return round(lat, 4), round(lng, 4)


def _map_status(api_status):
    mapping = {
        'scheduled': 'scheduled',
        'active': 'enroute',
        'landed': 'landed',
        'cancelled': 'cancelled',
        'incident': 'incident',
        'diverted': 'diverted',
    }
    return mapping.get(api_status, api_status or 'unknown')


def _transform_flight(raw, index):
    dep = raw.get('departure') or {}
    arr = raw.get('arrival') or {}
    airline = raw.get('airline') or {}
    flight = raw.get('flight') or {}
    aircraft = raw.get('aircraft') or {}
    live = raw.get('live') or {}

    dep_iata = dep.get('iata') or ''
    arr_iata = arr.get('iata') or ''
    api_status = raw.get('flight_status') or 'active'

    if live and live.get('latitude') is not None:
        lat = round(live['latitude'], 4)
        lng = round(live['longitude'], 4)
        altitude_m = live.get('altitude') or 0
        altitude_ft = round(altitude_m * 3.28084)
        speed_kmh = live.get('speed_horizontal') or 0
        speed_kts = round(speed_kmh * 0.539957)
        heading = round(live.get('direction') or 0, 1)
        is_ground = live.get('is_ground', False)
    else:
        lat, lng = _estimate_position(dep_iata, arr_iata, api_status)
        altitude_ft = 35000 if api_status == 'active' else 0
        speed_kts = 450 if api_status == 'active' else 0
        heading = 0
        is_ground = api_status in ('scheduled', 'landed', 'cancelled')

    return {
        'id': index,
        'callsign': flight.get('iata') or flight.get('icao') or (f"{airline.get('iata', 'XX')}{flight.get('number', '')}" if flight.get('number') else f"FL{index:03d}"),
        'flight_number': flight.get('number') or '',
        'airline': airline.get('name') or 'Unknown',
        'airline_iata': airline.get('iata') or '',
        'aircraft': aircraft.get('iata') or 'Unknown',
        'registration': aircraft.get('registration') or '',
        'origin': dep_iata,
        'origin_name': dep.get('airport') or '',
        'destination': arr_iata,
        'destination_name': arr.get('airport') or '',
        'lat': lat,
        'lng': lng,
        'altitude': altitude_ft,
        'speed': speed_kts,
        'heading': heading,
        'status': _map_status(api_status),
        'flight_date': raw.get('flight_date') or '',
        'departure_scheduled': dep.get('scheduled') or '',
        'arrival_scheduled': arr.get('scheduled') or '',
        'departure_delay': dep.get('delay'),
        'arrival_delay': arr.get('delay'),
        'terminal': dep.get('terminal') or '',
        'gate': dep.get('gate') or '',
        'is_ground': is_ground,
        'live_tracking': live.get('latitude') is not None,
    }


def _fetch_live_flights():
    api_key, base_url, cache_ttl = _get_config()
    now = time.time()

    if _cache['flights'] and (now - _cache['last_fetch']) < cache_ttl:
        return _cache['flights'], _cache['stale'], _cache['error']

    try:
        url = f"{base_url}/flights"
        params = {
            'access_key': api_key,
            'flight_status': 'active',
            'limit': 100,
        }
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        if 'error' in data:
            err_msg = data['error'].get('message', 'Unknown API error')
            print(f"[AviationStack] API error: {err_msg}")
            _cache['stale'] = True
            _cache['error'] = err_msg
            return _cache['flights'], True, err_msg

        raw_flights = data.get('data') or []
        transformed = [_transform_flight(f, i) for i, f in enumerate(raw_flights)]

        _cache['flights'] = transformed
        _cache['last_fetch'] = now
        _cache['stale'] = False
        _cache['error'] = None

        print(f"[AviationStack] Fetched {len(transformed)} live flights")
        return transformed, False, None

    except requests.RequestException as e:
        print(f"[AviationStack] Network error: {e}")
        _cache['stale'] = True
        _cache['error'] = str(e)
        return _cache['flights'], True, str(e)


def get_cached_flights():
    flights, stale, error = _fetch_live_flights()
    return flights


@flights_bp.route('/api/flights')
def get_flights():
    flights, stale, error = _fetch_live_flights()

    airports_in_use = set()
    for f in flights:
        if f['origin']:
            airports_in_use.add(f['origin'])
        if f['destination']:
            airports_in_use.add(f['destination'])

    active_airports = {}
    for code in airports_in_use:
        if code in AIRPORTS:
            active_airports[code] = AIRPORTS[code]
        else:
            active_airports[code] = {'name': code, 'lat': 0, 'lng': 0}

    response = {
        'flights': flights,
        'count': len(flights),
        'airports': active_airports,
        'source': 'AviationStack Real-Time API',
        'cache_age_seconds': round(time.time() - _cache['last_fetch']) if _cache['last_fetch'] else None,
    }

    if stale:
        response['stale'] = True
        response['warning'] = error or 'Serving cached data'

    return jsonify(response)


@flights_bp.route('/api/flights/stats')
def get_flight_stats():
    flights, _, _ = _fetch_live_flights()

    stats = {
        'total': len(flights),
        'enroute': len([f for f in flights if f['status'] == 'enroute']),
        'landed': len([f for f in flights if f['status'] == 'landed']),
        'scheduled': len([f for f in flights if f['status'] == 'scheduled']),
        'cancelled': len([f for f in flights if f['status'] == 'cancelled']),
        'diverted': len([f for f in flights if f['status'] == 'diverted']),
        'incident': len([f for f in flights if f['status'] == 'incident']),
        'with_live_tracking': len([f for f in flights if f.get('live_tracking')]),
        'source': 'AviationStack Real-Time API',
    }
    return jsonify(stats)
