import math
import heapq
import numpy as np
from typing import Dict, List, Any, Tuple, Optional, Set

EARTH_RADIUS_NM = 3440.065
AVG_GROUND_SPEED_KTS = 450.0
GRID_RESOLUTION_DEG = 2.5
BOUNDING_PAD_DEG = 15.0

AIRPORTS: Dict[str, Tuple[float, float]] = {
    'LHR': (51.47, -0.45), 'CDG': (49.01, 2.55), 'FRA': (50.04, 8.56),
    'IST': (41.28, 28.75), 'TLV': (32.01, 34.89), 'AUH': (24.43, 54.65),
    'DXB': (25.25, 55.37), 'MCT': (23.59, 58.28), 'DOH': (25.27, 51.61),
    'BAH': (26.27, 50.63), 'BOM': (19.09, 72.87), 'DEL': (28.56, 77.10),
    'SIN': (1.36, 103.99), 'HKG': (22.31, 113.92), 'SZX': (22.64, 113.81),
    'CAN': (23.39, 113.30), 'BKK': (13.69, 100.75), 'KUL': (2.75, 101.71),
    'ICN': (37.46, 126.44), 'NRT': (35.77, 140.39), 'SYD': (-33.95, 151.18),
    'JFK': (40.64, -73.78), 'LAX': (33.94, -118.41), 'ORD': (41.97, -87.91),
    'SFO': (37.62, -122.38), 'BLR': (13.20, 77.71),
}

PENALTY_ZONES: List[Dict[str, Any]] = [
    {'center': (32.0, 35.0), 'radius_nm': 400, 'penalty': 5.0,
     'type': 'conflict', 'name': 'Eastern Mediterranean Conflict'},
    {'center': (26.0, 52.0), 'radius_nm': 350, 'penalty': 4.0,
     'type': 'congestion', 'name': 'Arabian Gulf Congestion'},
    {'center': (25.0, 55.5), 'radius_nm': 200, 'penalty': 8.0,
     'type': 'closure', 'name': 'DXB Terminal Closure'},
    {'center': (20.0, 115.0), 'radius_nm': 300, 'penalty': 2.5,
     'type': 'congestion', 'name': 'South China Sea Congestion'},
    {'center': (41.0, -74.0), 'radius_nm': 200, 'penalty': 1.5,
     'type': 'weather', 'name': 'US Northeast Blizzard'},
    {'center': (24.0, 56.0), 'radius_nm': 150, 'penalty': 3.0,
     'type': 'weather', 'name': 'Arabian Dust Storm'},
]

WEATHER_ZONES: List[Dict[str, Any]] = [
    {'center': (41.0, -74.0), 'radius_nm': 300, 'fuel_multiplier': 1.15,
     'type': 'blizzard'},
    {'center': (24.0, 56.0), 'radius_nm': 200, 'fuel_multiplier': 1.08,
     'type': 'sandstorm'},
    {'center': (17.0, 115.0), 'radius_nm': 250, 'fuel_multiplier': 1.12,
     'type': 'storm'},
]


def haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return EARTH_RADIUS_NM * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def initial_bearing(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    return math.degrees(math.atan2(x, y)) % 360.0


def intermediate_point(lat1, lon1, lat2, lon2, fraction):
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    d = 2 * math.asin(math.sqrt(
        math.sin((lat2 - lat1) / 2) ** 2 +
        math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    ))
    if d < 1e-10:
        return math.degrees(lat1), math.degrees(lon1)
    a_coeff = math.sin((1 - fraction) * d) / math.sin(d)
    b_coeff = math.sin(fraction * d) / math.sin(d)
    x = a_coeff * math.cos(lat1) * math.cos(lon1) + b_coeff * math.cos(lat2) * math.cos(lon2)
    y = a_coeff * math.cos(lat1) * math.sin(lon1) + b_coeff * math.cos(lat2) * math.sin(lon2)
    z = a_coeff * math.sin(lat1) + b_coeff * math.sin(lat2)
    return math.degrees(math.atan2(z, math.sqrt(x ** 2 + y ** 2))), math.degrees(math.atan2(y, x))


def _point_zone_penalty(lat, lon):
    total = 0.0
    for zone in PENALTY_ZONES:
        dist = haversine(lat, lon, zone['center'][0], zone['center'][1])
        if dist < zone['radius_nm']:
            proximity = 1.0 - (dist / zone['radius_nm'])
            total += zone['penalty'] * proximity
    return total


def _point_fuel_multiplier(lat, lon):
    mx = 1.0
    for zone in WEATHER_ZONES:
        dist = haversine(lat, lon, zone['center'][0], zone['center'][1])
        if dist < zone['radius_nm']:
            mx = max(mx, zone['fuel_multiplier'])
    return mx


def _generate_grid(lat1, lon1, lat2, lon2, resolution=GRID_RESOLUTION_DEG):
    min_lat = min(lat1, lat2) - BOUNDING_PAD_DEG
    max_lat = max(lat1, lat2) + BOUNDING_PAD_DEG
    min_lon = min(lon1, lon2) - BOUNDING_PAD_DEG
    max_lon = max(lon1, lon2) + BOUNDING_PAD_DEG

    min_lat = max(-85.0, min_lat)
    max_lat = min(85.0, max_lat)

    if max_lon - min_lon > 180:
        min_lon = max(min_lon, -180.0)
        max_lon = min(max_lon, 180.0)

    nodes = {}
    lat = min_lat
    while lat <= max_lat:
        lon = min_lon
        while lon <= max_lon:
            key = (round(lat, 2), round(lon, 2))
            nodes[key] = {'penalty': _point_zone_penalty(lat, lon),
                          'fuel_mult': _point_fuel_multiplier(lat, lon)}
            lon += resolution
        lat += resolution
    return nodes


def _get_neighbors(node, grid, max_dist_nm=600):
    lat, lon = node
    neighbors = []
    for dlat in [-GRID_RESOLUTION_DEG, 0, GRID_RESOLUTION_DEG]:
        for dlon in [-GRID_RESOLUTION_DEG, 0, GRID_RESOLUTION_DEG]:
            if dlat == 0 and dlon == 0:
                continue
            n = (round(lat + dlat, 2), round(lon + dlon, 2))
            if n in grid:
                dist = haversine(lat, lon, n[0], n[1])
                if dist <= max_dist_nm:
                    neighbors.append((n, dist))
    return neighbors


def _a_star_grid(origin_ll, dest_ll, grid):
    start = min(grid.keys(), key=lambda k: haversine(k[0], k[1], origin_ll[0], origin_ll[1]))
    goal = min(grid.keys(), key=lambda k: haversine(k[0], k[1], dest_ll[0], dest_ll[1]))

    if start == goal:
        return [origin_ll, dest_ll], haversine(origin_ll[0], origin_ll[1], dest_ll[0], dest_ll[1]), 0.0

    open_set = [(0.0, 0, start, [start], 0.0, 0.0)]
    visited: Set[Tuple[float, float]] = set()
    counter = 0

    while open_set:
        f, _, current, path, g_cost, g_dist = heapq.heappop(open_set)

        if current == goal:
            full_path = [origin_ll] + path + [dest_ll]
            total_dist = g_dist + haversine(origin_ll[0], origin_ll[1], path[0][0], path[0][1])
            total_dist += haversine(path[-1][0], path[-1][1], dest_ll[0], dest_ll[1])
            return full_path, round(total_dist, 1), round(g_cost, 1)

        if current in visited:
            continue
        visited.add(current)

        for neighbor, seg_dist in _get_neighbors(current, grid):
            if neighbor in visited:
                continue
            n_info = grid[neighbor]
            seg_cost = seg_dist * n_info['fuel_mult'] + n_info['penalty'] * 100.0
            new_g = g_cost + seg_cost
            new_dist = g_dist + seg_dist
            h = haversine(neighbor[0], neighbor[1], goal[0], goal[1])
            counter += 1
            heapq.heappush(open_set, (new_g + h, counter, neighbor, path + [neighbor], new_g, new_dist))

    return None, float('inf'), float('inf')


def _smooth_path(path, grid):
    if len(path) <= 2:
        return path

    smoothed = [path[0]]
    i = 0
    while i < len(path) - 1:
        best_j = i + 1
        for j in range(len(path) - 1, i + 1, -1):
            clear = True
            steps = max(2, int(haversine(path[i][0], path[i][1], path[j][0], path[j][1]) / (GRID_RESOLUTION_DEG * 60)))
            for s in range(1, steps):
                frac = s / steps
                mid_lat, mid_lon = intermediate_point(path[i][0], path[i][1], path[j][0], path[j][1], frac)
                if _point_zone_penalty(mid_lat, mid_lon) > 3.0:
                    clear = False
                    break
            if clear:
                best_j = j
                break
        smoothed.append(path[best_j])
        i = best_j

    return smoothed


def _path_to_coordinates(path):
    coords = []
    for p in path:
        coords.append([round(p[0], 4), round(p[1], 4)])
    return coords


def _compute_path_stats(path):
    total_dist = 0.0
    total_penalty = 0.0
    max_fuel = 1.0
    for i in range(len(path) - 1):
        seg_dist = haversine(path[i][0], path[i][1], path[i + 1][0], path[i + 1][1])
        total_dist += seg_dist
        mid_lat = (path[i][0] + path[i + 1][0]) / 2
        mid_lon = (path[i][1] + path[i + 1][1]) / 2
        total_penalty += _point_zone_penalty(mid_lat, mid_lon)
        max_fuel = max(max_fuel, _point_fuel_multiplier(mid_lat, mid_lon))
    return round(total_dist, 1), round(total_penalty, 2), round(max_fuel, 3)


def _zones_affected(path):
    affected = []
    seen = set()
    for p in path:
        for zone in PENALTY_ZONES:
            dist = haversine(p[0], p[1], zone['center'][0], zone['center'][1])
            if dist < zone['radius_nm'] and zone['name'] not in seen:
                affected.append({'name': zone['name'], 'type': zone['type'],
                                 'penalty': zone['penalty']})
                seen.add(zone['name'])
    return affected


def _generate_gc_waypoints(lat1, lon1, lat2, lon2, n_points=20):
    points = []
    for i in range(n_points + 1):
        frac = i / n_points
        lat, lon = intermediate_point(lat1, lon1, lat2, lon2, frac)
        points.append((round(lat, 4), round(lon, 4)))
    return points


class TrajectoryOptimizer:

    def __init__(self):
        self._cache = {}

    def optimize(self, origin, destination):
        if origin not in AIRPORTS or destination not in AIRPORTS:
            return {'error': f'Unknown airport code: {origin} or {destination}'}

        if origin == destination:
            return {'error': 'Origin and destination must differ'}

        o_lat, o_lon = AIRPORTS[origin]
        d_lat, d_lon = AIRPORTS[destination]

        gc_dist = haversine(o_lat, o_lon, d_lat, d_lon)
        gc_waypoints = _generate_gc_waypoints(o_lat, o_lon, d_lat, d_lon)
        gc_penalty = sum(_point_zone_penalty(p[0], p[1]) for p in gc_waypoints) / len(gc_waypoints)
        gc_fuel = max(_point_fuel_multiplier(p[0], p[1]) for p in gc_waypoints)
        gc_time_hrs = gc_dist / AVG_GROUND_SPEED_KTS

        grid = _generate_grid(o_lat, o_lon, d_lat, d_lon)
        raw_path, opt_dist, opt_cost = _a_star_grid((o_lat, o_lon), (d_lat, d_lon), grid)

        if raw_path is None:
            return {'error': 'No viable route found'}

        smoothed = _smooth_path(raw_path, grid)
        opt_dist_s, opt_penalty_s, opt_fuel_s = _compute_path_stats(smoothed)
        opt_time_hrs = opt_dist_s / AVG_GROUND_SPEED_KTS

        dist_diff = opt_dist_s - gc_dist
        time_diff_min = round((opt_time_hrs - gc_time_hrs) * 60.0, 0)
        fuel_saving_pct = round((1.0 - opt_fuel_s / max(gc_fuel, 1.001)) * 100.0, 1)

        safety_score = round(max(0, min(100, 100 - opt_penalty_s * 5.0)), 1)
        gc_safety = round(max(0, min(100, 100 - gc_penalty * 20.0)), 1)

        if safety_score > gc_safety + 10:
            priority = 'safety-optimal'
        elif fuel_saving_pct > 3.0:
            priority = 'fuel-optimal'
        elif time_diff_min < 0:
            priority = 'time-optimal'
        else:
            priority = 'balanced'

        zones_hit_gc = _zones_affected(gc_waypoints)
        zones_hit_opt = _zones_affected(smoothed)
        zones_avoided = [z for z in zones_hit_gc if z['name'] not in [zo['name'] for zo in zones_hit_opt]]

        reasons = []
        if zones_avoided:
            avoided_names = [z['name'] for z in zones_avoided]
            reasons.append(f"Route avoids: {', '.join(avoided_names)}")
        if safety_score > gc_safety + 5:
            reasons.append(f"Safety improved from {gc_safety}% to {safety_score}%")
        if fuel_saving_pct > 1.0:
            reasons.append(f"Fuel saving of {fuel_saving_pct}%")
        if not reasons:
            reasons.append("Great Circle route is already efficient and clear")

        bearing = round(initial_bearing(o_lat, o_lon, d_lat, d_lon), 1)

        return {
            'origin': origin,
            'destination': destination,
            'initial_bearing': bearing,
            'original_route': {
                'path': [origin, destination],
                'coordinates': _path_to_coordinates(gc_waypoints),
                'distance_nm': round(gc_dist, 1),
                'estimated_time_hrs': round(gc_time_hrs, 1),
                'zone_penalty': round(gc_penalty, 2),
                'conflict_free': gc_penalty < 0.5,
                'fuel_multiplier': gc_fuel,
                'safety_score': gc_safety,
                'zones_affected': zones_hit_gc,
            },
            'optimized_route': {
                'path': [f"WPT_{i}" for i in range(len(smoothed))],
                'coordinates': _path_to_coordinates(smoothed),
                'distance_nm': opt_dist_s,
                'estimated_time_hrs': round(opt_time_hrs, 1),
                'zone_penalty': opt_penalty_s,
                'conflict_free': opt_penalty_s < 1.0,
                'avg_fuel_multiplier': opt_fuel_s,
                'safety_score': safety_score,
                'waypoint_count': len(smoothed),
                'zones_affected': zones_hit_opt,
            },
            'comparison': {
                'distance_diff_nm': round(dist_diff, 1),
                'time_diff_min': time_diff_min,
                'fuel_saving_pct': fuel_saving_pct,
                'safety_score': safety_score,
                'priority': priority,
                'conflict_free': opt_penalty_s < 1.0,
                'zones_avoided': zones_avoided,
            },
            'recommendation': '. '.join(reasons) + '.',
            'algorithm': 'Dynamic Fine-Mesh Grid A* with Great Circle Physics',
            'grid_resolution_deg': GRID_RESOLUTION_DEG,
            'grid_nodes_evaluated': len(grid),
        }

    def optimize_multiple(self, route_pairs):
        return [self.optimize(o, d) for o, d in route_pairs]

    def get_available_routes(self):
        return sorted(AIRPORTS.keys())
