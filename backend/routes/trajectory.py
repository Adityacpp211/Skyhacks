"""Trajectory optimization API route — uses A* pathfinding."""

from flask import Blueprint, jsonify, request

trajectory_bp = Blueprint('trajectory', __name__)

_optimizer = None


def set_optimizer(optimizer):
    global _optimizer
    _optimizer = optimizer


@trajectory_bp.route('/api/trajectory/optimize', methods=['POST'])
def optimize_route():
    if _optimizer is None:
        return jsonify({'error': 'Optimizer not initialized'}), 503
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data. Send JSON with "origin" and "destination"'}), 400
    
    origin = data.get('origin', '').upper()
    destination = data.get('destination', '').upper()
    
    if not origin or not destination:
        return jsonify({'error': 'Both origin and destination required'}), 400
    
    result = _optimizer.optimize(origin, destination)
    return jsonify(result)


@trajectory_bp.route('/api/trajectory/optimize/batch', methods=['POST'])
def optimize_batch():
    """Optimize multiple routes at once."""
    if _optimizer is None:
        return jsonify({'error': 'Optimizer not initialized'}), 503
    
    data = request.get_json()
    routes = data.get('routes', [])
    
    results = []
    for route in routes:
        origin = route.get('origin', '').upper()
        dest = route.get('destination', '').upper()
        if origin and dest:
            results.append(_optimizer.optimize(origin, dest))
    
    return jsonify({'results': results, 'count': len(results)})


@trajectory_bp.route('/api/trajectory/airports')
def get_airports():
    if _optimizer is None:
        return jsonify({'error': 'Optimizer not initialized'}), 503
    return jsonify({'airports': _optimizer.get_available_routes()})


# Pre-computed optimized routes for common display
DEFAULT_ROUTES = [
    ('LHR', 'SIN'), ('FRA', 'HKG'), ('BOM', 'DXB'), ('DEL', 'DOH'),
    ('LHR', 'BOM'), ('CDG', 'BKK')
]


@trajectory_bp.route('/api/trajectory/defaults')
def get_default_routes():
    """Get pre-optimized routes for dashboard display."""
    if _optimizer is None:
        return jsonify({'error': 'Optimizer not initialized'}), 503
    
    results = [_optimizer.optimize(o, d) for o, d in DEFAULT_ROUTES]
    return jsonify({'routes': results, 'count': len(results)})
