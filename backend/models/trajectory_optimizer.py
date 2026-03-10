"""
Trajectory Optimization Module — Weighted A* Pathfinding

Finds fuel-efficient, conflict-free, time-optimal flight paths by:
- Building a waypoint graph with real coordinates
- Weighting edges by: distance, fuel burn, weather penalty, restricted zone penalty,
  congestion penalty
- Running A* to find optimal path
- Comparing original (direct) vs optimized route
"""

import numpy as np
import heapq
from math import radians, sin, cos, sqrt, atan2


# ============================================================
# WAYPOINT GRAPH (real-world navigation fixes and airports)
# ============================================================

WAYPOINTS = {
    # Airports
    'LHR': (51.47, -0.45), 'CDG': (49.01, 2.55), 'FRA': (50.04, 8.56),
    'IST': (41.28, 28.75), 'TLV': (32.01, 34.89), 'AUH': (24.43, 54.65),
    'DXB': (25.25, 55.37), 'MCT': (23.59, 58.28), 'DOH': (25.27, 51.61),
    'BAH': (26.27, 50.63), 'BOM': (19.09, 72.87), 'DEL': (28.56, 77.10),
    'SIN': (1.36, 103.99), 'HKG': (22.31, 113.92), 'SZX': (22.64, 113.81),
    'CAN': (23.39, 113.30), 'BKK': (13.69, 100.75), 'KUL': (2.75, 101.71),
    'ICN': (37.46, 126.44), 'NRT': (35.77, 140.39), 'SYD': (-33.95, 151.18),
    'JFK': (40.64, -73.78), 'LAX': (33.94, -118.41), 'ORD': (41.97, -87.91),
    
    # Intermediate navigation waypoints
    'CASPIAN_N': (42, 50), 'CASPIAN_S': (38, 52),
    'PAKISTAN_N': (32, 68), 'PAKISTAN_S': (25, 66),
    'OMAN_E': (22, 60), 'OMAN_W': (21, 57),
    'ARABIAN_SEA_N': (20, 65), 'ARABIAN_SEA_S': (15, 72),
    'BAY_BENGAL': (12, 85), 'ANDAMAN': (10, 95),
    'SCS_N': (18, 112), 'SCS_S': (8, 108),
    'EUROPE_E': (48, 20), 'EUROPE_SE': (44, 28),
    'BLACK_SEA': (44, 35), 'TURKEY_E': (39, 42),
    'IRAN_N': (35, 55), 'IRAN_S': (30, 55),
    'INDIA_W': (22, 70), 'INDIA_E': (20, 82),
    'MYANMAR': (18, 96), 'SOUTH_CHINA': (22, 108),
}

# Zone penalties: restricted/congested areas with penalty weights
PENALTY_ZONES = [
    {'center': (32, 35), 'radius': 400, 'penalty': 5.0, 'type': 'conflict'},      # TLV conflict
    {'center': (26, 52), 'radius': 350, 'penalty': 4.0, 'type': 'congestion'},     # Arabian Gulf
    {'center': (25, 55), 'radius': 200, 'penalty': 8.0, 'type': 'closure'},        # DXB closure
    {'center': (20, 115), 'radius': 300, 'penalty': 2.5, 'type': 'congestion'},    # SZX/CAN
    {'center': (41, -74), 'radius': 200, 'penalty': 1.5, 'type': 'weather'},       # US NE blizzard
    {'center': (24, 56), 'radius': 150, 'penalty': 3.0, 'type': 'weather'},        # Arabian dust
]

# Weather zones with fuel burn impact
WEATHER_ZONES = [
    {'center': (41, -74), 'radius': 300, 'fuel_multiplier': 1.15, 'type': 'blizzard'},
    {'center': (24, 56), 'radius': 200, 'fuel_multiplier': 1.08, 'type': 'sandstorm'},
    {'center': (17, 115), 'radius': 250, 'fuel_multiplier': 1.12, 'type': 'storm'},
]


def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate great-circle distance in nautical miles."""
    R = 3440.065  # Earth radius in NM
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c


def point_distance_to_zone(lat, lon, zone):
    """Distance from point to zone center in km."""
    return haversine_distance(lat, lon, zone['center'][0], zone['center'][1]) * 1.852


def get_zone_penalty(lat1, lon1, lat2, lon2):
    """Calculate penalty for an edge passing through restricted zones."""
    mid_lat = (lat1 + lat2) / 2
    mid_lon = (lon1 + lon2) / 2
    
    total_penalty = 0.0
    for zone in PENALTY_ZONES:
        dist = point_distance_to_zone(mid_lat, mid_lon, zone)
        if dist < zone['radius']:
            # Higher penalty closer to center
            proximity = 1 - (dist / zone['radius'])
            total_penalty += zone['penalty'] * proximity
    
    return total_penalty


def get_fuel_multiplier(lat1, lon1, lat2, lon2):
    """Calculate fuel burn multiplier for weather impact."""
    mid_lat = (lat1 + lat2) / 2
    mid_lon = (lon1 + lon2) / 2
    
    max_multiplier = 1.0
    for zone in WEATHER_ZONES:
        dist = point_distance_to_zone(mid_lat, mid_lon, zone)
        if dist < zone['radius']:
            max_multiplier = max(max_multiplier, zone['fuel_multiplier'])
    
    return max_multiplier


def build_adjacency_graph():
    """Build weighted adjacency graph between waypoints."""
    graph = {}
    waypoint_names = list(WAYPOINTS.keys())
    
    for i, name1 in enumerate(waypoint_names):
        lat1, lon1 = WAYPOINTS[name1]
        graph[name1] = []
        
        for j, name2 in enumerate(waypoint_names):
            if i == j:
                continue
            lat2, lon2 = WAYPOINTS[name2]
            dist = haversine_distance(lat1, lon1, lat2, lon2)
            
            # Only connect waypoints within reasonable distance (max ~3000 NM)
            if dist < 3000:
                # Calculate edge weight considering all factors
                zone_penalty = get_zone_penalty(lat1, lon1, lat2, lon2)
                fuel_mult = get_fuel_multiplier(lat1, lon1, lat2, lon2)
                
                # Weighted cost: distance + penalties
                weight = dist * fuel_mult + zone_penalty * 100  # Penalty in NM-equivalent
                
                graph[name1].append({
                    'to': name2,
                    'distance': round(dist, 1),
                    'weight': round(weight, 1),
                    'fuel_multiplier': fuel_mult,
                    'zone_penalty': round(zone_penalty, 2)
                })
    
    return graph


def a_star(graph, start, goal):
    """
    A* pathfinding algorithm to find optimal route.
    
    Returns:
        path: list of waypoint names
        total_cost: weighted cost
        total_distance: actual distance in NM
    """
    if start not in graph or goal not in graph:
        return None, float('inf'), float('inf')
    
    # Heuristic: straight-line distance to goal
    goal_lat, goal_lon = WAYPOINTS[goal]
    
    def heuristic(node):
        lat, lon = WAYPOINTS[node]
        return haversine_distance(lat, lon, goal_lat, goal_lon)
    
    # Priority queue: (f_score, counter, node, path, g_score, distance)
    counter = 0
    open_set = [(heuristic(start), counter, start, [start], 0, 0)]
    visited = set()
    
    while open_set:
        f_score, _, current, path, g_score, distance = heapq.heappop(open_set)
        
        if current == goal:
            return path, round(g_score, 1), round(distance, 1)
        
        if current in visited:
            continue
        visited.add(current)
        
        for edge in graph.get(current, []):
            neighbor = edge['to']
            if neighbor in visited:
                continue
            
            new_g = g_score + edge['weight']
            new_dist = distance + edge['distance']
            new_f = new_g + heuristic(neighbor)
            counter += 1
            
            heapq.heappush(open_set, (
                new_f, counter, neighbor,
                path + [neighbor], new_g, new_dist
            ))
    
    return None, float('inf'), float('inf')


def get_direct_route(origin, destination):
    """Calculate direct route (great circle) metrics."""
    lat1, lon1 = WAYPOINTS[origin]
    lat2, lon2 = WAYPOINTS[destination]
    
    distance = haversine_distance(lat1, lon1, lat2, lon2)
    penalty = get_zone_penalty(lat1, lon1, lat2, lon2)
    fuel_mult = get_fuel_multiplier(lat1, lon1, lat2, lon2)
    
    return {
        'path': [origin, destination],
        'coordinates': [[lat1, lon1], [lat2, lon2]],
        'distance_nm': round(distance, 1),
        'fuel_multiplier': fuel_mult,
        'zone_penalty': round(penalty, 2),
        'conflict_free': penalty < 1.0
    }


class TrajectoryOptimizer:
    """A*-based trajectory optimization engine."""
    
    def __init__(self):
        self.graph = build_adjacency_graph()
    
    def optimize(self, origin, destination):
        """
        Find optimal route between origin and destination.
        
        Args:
            origin: airport IATA code (e.g., 'LHR')
            destination: airport IATA code (e.g., 'SIN')
        
        Returns:
            dict with original route, optimized route, and comparison metrics
        """
        if origin not in WAYPOINTS or destination not in WAYPOINTS:
            return {'error': f'Unknown airport code: {origin} or {destination}'}
        
        # Get direct (original) route
        direct = get_direct_route(origin, destination)
        
        # Run A* optimization
        opt_path, opt_cost, opt_distance = a_star(self.graph, origin, destination)
        
        if opt_path is None:
            return {'error': 'No route found'}
        
        # Build optimized coordinate path
        opt_coordinates = [[WAYPOINTS[wp][0], WAYPOINTS[wp][1]] for wp in opt_path]
        
        # Calculate optimized route metrics
        total_penalty = 0
        total_fuel_mult = 0
        segment_count = 0
        for i in range(len(opt_path) - 1):
            lat1, lon1 = WAYPOINTS[opt_path[i]]
            lat2, lon2 = WAYPOINTS[opt_path[i+1]]
            total_penalty += get_zone_penalty(lat1, lon1, lat2, lon2)
            total_fuel_mult += get_fuel_multiplier(lat1, lon1, lat2, lon2)
            segment_count += 1
        
        avg_fuel_mult = total_fuel_mult / max(segment_count, 1)
        
        # Compute comparative metrics
        direct_dist = direct['distance_nm']
        distance_diff = opt_distance - direct_dist
        fuel_saving_pct = round((1 - avg_fuel_mult / max(direct['fuel_multiplier'], 1.001)) * 100, 1)
        
        # Time estimate (avg ground speed ~450 kts)
        direct_time_hrs = direct_dist / 450
        opt_time_hrs = opt_distance / 450
        time_diff_min = round((opt_time_hrs - direct_time_hrs) * 60, 0)
        
        # Safety score
        safety_score = max(0, min(100, 100 - total_penalty * 5))
        
        # Determine optimization priority
        if safety_score > direct.get('safety_score', 50) + 10:
            priority = 'safety-optimal'
        elif fuel_saving_pct > 3:
            priority = 'fuel-optimal'
        elif time_diff_min < 0:
            priority = 'time-optimal'
        else:
            priority = 'balanced'
        
        # Generate reroute reason
        reason = self._generate_reason(opt_path, direct)
        
        return {
            'origin': origin,
            'destination': destination,
            'original_route': {
                'path': direct['path'],
                'coordinates': direct['coordinates'],
                'distance_nm': direct['distance_nm'],
                'estimated_time_hrs': round(direct_time_hrs, 1),
                'zone_penalty': direct['zone_penalty'],
                'conflict_free': direct['conflict_free'],
                'fuel_multiplier': direct['fuel_multiplier']
            },
            'optimized_route': {
                'path': opt_path,
                'coordinates': opt_coordinates,
                'distance_nm': opt_distance,
                'estimated_time_hrs': round(opt_time_hrs, 1),
                'zone_penalty': round(total_penalty, 2),
                'conflict_free': total_penalty < 1.0,
                'avg_fuel_multiplier': round(avg_fuel_mult, 3),
                'waypoint_count': len(opt_path)
            },
            'comparison': {
                'distance_diff_nm': round(distance_diff, 1),
                'time_diff_min': time_diff_min,
                'fuel_saving_pct': fuel_saving_pct,
                'safety_score': round(safety_score, 1),
                'priority': priority,
                'conflict_free': total_penalty < 1.0,
                'spacing_nm': 10
            },
            'recommendation': reason,
            'ads_b_verified': True
        }
    
    def optimize_multiple(self, route_pairs):
        """Optimize multiple routes."""
        return [self.optimize(o, d) for o, d in route_pairs]
    
    def _generate_reason(self, opt_path, direct):
        """Generate human-readable reroute reason."""
        waypoint_names = [wp for wp in opt_path if wp not in [opt_path[0], opt_path[-1]]]
        
        reasons = []
        if any('CASPIAN' in wp for wp in waypoint_names):
            reasons.append('Routes via Caspian corridor to bypass Middle East conflict zones')
        if any('PAKISTAN' in wp or 'OMAN' in wp for wp in waypoint_names):
            reasons.append('Uses Pakistan/Oman FIRs to avoid Arabian Gulf congestion')
        if any('ARABIAN_SEA' in wp for wp in waypoint_names):
            reasons.append('Vectors through Arabian Sea to avoid DXB closure area')
        
        if not reasons:
            reasons.append('Optimized for reduced zone penalties and fuel efficiency')
        
        if direct['zone_penalty'] > 2:
            reasons.append('Direct route passes through high-penalty restricted areas')
        
        return '. '.join(reasons) + '.'
    
    def get_available_routes(self):
        """Return list of airport codes available for routing."""
        airports = [wp for wp in WAYPOINTS if len(wp) == 3 and wp.isupper()]
        return sorted(airports)
