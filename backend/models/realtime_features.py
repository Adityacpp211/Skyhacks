
import math
import numpy as np
from typing import Dict, List, Any, Optional


def count_flights_in_sector(sector: Dict, flights: List[Dict]) -> int:
    lat_min, lat_max = sector['lat_range']
    lng_min, lng_max = sector['lng_range']
    count = 0
    for f in flights:
        flat = f.get('lat')
        flng = f.get('lng')
        if flat is not None and flng is not None:
            if lat_min <= flat <= lat_max and lng_min <= flng <= lng_max:
                count += 1
    return count


def get_sector_flights(sector: Dict, flights: List[Dict]) -> List[Dict]:
    lat_min, lat_max = sector['lat_range']
    lng_min, lng_max = sector['lng_range']
    result = []
    for f in flights:
        flat = f.get('lat')
        flng = f.get('lng')
        if flat is not None and flng is not None:
            if lat_min <= flat <= lat_max and lng_min <= flng <= lng_max:
                result.append(f)
    return result


def compute_traffic_density(sector: Dict, flights: List[Dict]) -> float:
    sector_flights = get_sector_flights(sector, flights)
    lat_min, lat_max = sector['lat_range']
    lng_min, lng_max = sector['lng_range']
    area_sq_deg = max(0.01, (lat_max - lat_min) * (lng_max - lng_min))
    return round(len(sector_flights) / area_sq_deg, 4)


def compute_speed_variance(sector: Dict, flights: List[Dict]) -> float:
    sector_flights = get_sector_flights(sector, flights)
    speeds = [f.get('speed', 0) for f in sector_flights if f.get('speed', 0) > 0]
    if len(speeds) < 2:
        return 0.0
    return round(float(np.std(speeds)), 1)


def compute_heading_entropy(sector: Dict, flights: List[Dict]) -> float:
    sector_flights = get_sector_flights(sector, flights)
    headings = [f.get('heading', 0) for f in sector_flights if f.get('heading') is not None]
    if len(headings) < 2:
        return 0.0

    n_bins = 8
    bin_edges = np.linspace(0, 360, n_bins + 1)
    counts, _ = np.histogram(headings, bins=bin_edges)
    total = counts.sum()
    if total == 0:
        return 0.0

    proportions = counts.astype(float) / total
    entropy = -sum(p * math.log(p) for p in proportions if p > 0)
    max_entropy = math.log(n_bins)
    return round(float(entropy / max_entropy), 4) if max_entropy > 0 else 0.0


def compute_altitude_layer_saturation(sector: Dict, flights: List[Dict]) -> float:
    sector_flights = get_sector_flights(sector, flights)
    alts = [f.get('altitude', 0) for f in sector_flights
            if f.get('altitude', 0) > 0 and not f.get('is_ground', True)]

    if len(alts) < 1:
        return 0.0

    cruise_alts = [a for a in alts if 28000 <= a <= 43000]
    n_layers = 15
    if not cruise_alts:
        return 0.0

    layers_used = set()
    for a in cruise_alts:
        layer = int((a - 28000) / 1000)
        layers_used.add(min(layer, n_layers - 1))

    return round(len(layers_used) / n_layers, 4)


def compute_arrival_departure_ratio(sector: Dict, flights: List[Dict],
                                    airports: Optional[Dict] = None) -> float:
    sector_flights = get_sector_flights(sector, flights)
    if not sector_flights:
        return 0.5

    arriving = 0
    departing = 0
    lat_center = (sector['lat_range'][0] + sector['lat_range'][1]) / 2
    lng_center = (sector['lng_range'][0] + sector['lng_range'][1]) / 2

    for f in sector_flights:
        heading = f.get('heading', 0)
        flat = f.get('lat', lat_center)
        flng = f.get('lng', lng_center)

        dx = lng_center - flng
        dy = lat_center - flat
        if abs(dx) < 0.001 and abs(dy) < 0.001:
            arriving += 1
            continue

        bearing_to_center = math.degrees(math.atan2(dx, dy)) % 360

        angle_diff = abs(heading - bearing_to_center)
        if angle_diff > 180:
            angle_diff = 360 - angle_diff

        if angle_diff < 90:
            arriving += 1
        else:
            departing += 1

    total = arriving + departing
    if total == 0:
        return 0.5
    return round(arriving / total, 4)


def compute_disruption_score(sector: Dict, flights: List[Dict]) -> float:
    sector_flights = get_sector_flights(sector, flights)
    if not sector_flights:
        return 0.0

    score = 0.0
    for f in sector_flights:
        status = f.get('status', 'enroute')
        if status == 'diverted':
            score += 3.0
        elif status == 'cancelled':
            score += 2.0
        elif status == 'incident':
            score += 5.0

        dep_delay = f.get('departure_delay')
        if dep_delay is not None and dep_delay > 0:
            score += min(2.0, dep_delay / 30.0)

        arr_delay = f.get('arrival_delay')
        if arr_delay is not None and arr_delay > 0:
            score += min(1.5, arr_delay / 45.0)

    return round(min(10.0, score), 2)


def infer_weather_from_flights(sector: Dict, flights: List[Dict]) -> float:
    sector_flights = get_sector_flights(sector, flights)
    if not sector_flights:
        return 0.0

    indicators = []

    speeds = [f.get('speed', 0) for f in sector_flights if f.get('speed', 0) > 0]
    if speeds:
        avg_speed = float(np.mean(speeds))
        if avg_speed < 350:
            indicators.append(min(1.0, (350 - avg_speed) / 100.0))

    speed_var = compute_speed_variance(sector, flights)
    if speed_var > 40:
        indicators.append(min(1.0, (speed_var - 40) / 60.0))

    alts = [f.get('altitude', 0) for f in sector_flights
            if f.get('altitude', 0) > 0 and not f.get('is_ground', True)]
    if alts:
        avg_alt = float(np.mean(alts))
        if avg_alt < 30000:
            indicators.append(min(1.0, (30000 - avg_alt) / 10000.0))

    heading_ent = compute_heading_entropy(sector, flights)
    if heading_ent > 0.7:
        indicators.append(min(1.0, (heading_ent - 0.7) / 0.3))

    delays = []
    for f in sector_flights:
        dep_d = f.get('departure_delay')
        arr_d = f.get('arrival_delay')
        if dep_d is not None and dep_d > 0:
            delays.append(dep_d)
        if arr_d is not None and arr_d > 0:
            delays.append(arr_d)
    if delays:
        avg_delay = float(np.mean(delays))
        if avg_delay > 15:
            indicators.append(min(1.0, (avg_delay - 15) / 60.0))

    if not indicators:
        return 0.0

    raw = float(np.mean(indicators)) * 5.0
    return round(float(np.clip(raw, 0.0, 5.0)), 2)


def compute_capacity_pressure(sector: Dict, flights: List[Dict]) -> float:
    sector_flights = get_sector_flights(sector, flights)
    runway_count = sector.get('runway_count', 2)
    arrivals_per_runway_per_hour = 30
    max_capacity = runway_count * arrivals_per_runway_per_hour

    current_rate = len(sector_flights)
    if max_capacity <= 0:
        return 100.0

    raw_pct = (current_rate / max_capacity) * 100.0
    pressure = 100.0 / (1.0 + np.exp(-0.08 * (raw_pct - 60.0)))
    return round(float(np.clip(pressure, 0.0, 100.0)), 1)


def infer_visibility_from_flights(sector: Dict, flights: List[Dict]) -> float:
    sector_flights = get_sector_flights(sector, flights)
    if not sector_flights:
        return 8.0

    alts = [f.get('altitude', 0) for f in sector_flights
            if f.get('altitude', 0) > 0 and not f.get('is_ground', True)]

    if not alts:
        return 8.0

    avg_alt = float(np.mean(alts))
    low_alt_fraction = sum(1 for a in alts if a < 25000) / max(len(alts), 1)

    visibility = 8.0
    if low_alt_fraction > 0.3:
        visibility -= low_alt_fraction * 4.0
    if avg_alt < 30000:
        visibility -= (30000 - avg_alt) / 10000.0

    return round(float(np.clip(visibility, 1.0, 10.0)), 1)


def infer_wind_speed_from_flights(sector: Dict, flights: List[Dict]) -> float:
    sector_flights = get_sector_flights(sector, flights)
    if not sector_flights:
        return 10.0

    speed_var = compute_speed_variance(sector, flights)
    heading_ent = compute_heading_entropy(sector, flights)

    base_wind = 10.0
    if speed_var > 30:
        base_wind += (speed_var - 30) * 0.3
    if heading_ent > 0.5:
        base_wind += (heading_ent - 0.5) * 15.0

    return round(float(np.clip(base_wind, 2.0, 50.0)), 1)


def extract_all_features(sector: Dict, flights: List[Dict],
                         temporal_state: Optional[Dict] = None) -> Dict[str, Any]:
    from datetime import datetime
    hour = datetime.now().hour
    day_of_week = datetime.now().weekday()

    flight_count = count_flights_in_sector(sector, flights)
    traffic = max(flight_count, int(sector.get('base_traffic', 30) * 0.2))

    hour_sin = round(math.sin(2 * math.pi * hour / 24.0), 6)
    hour_cos = round(math.cos(2 * math.pi * hour / 24.0), 6)

    weather = infer_weather_from_flights(sector, flights)
    wind = infer_wind_speed_from_flights(sector, flights)
    vis = infer_visibility_from_flights(sector, flights)
    capacity = compute_capacity_pressure(sector, flights)
    disruptions = compute_disruption_score(sector, flights)
    density = compute_traffic_density(sector, flights)
    speed_var = compute_speed_variance(sector, flights)
    heading_ent = compute_heading_entropy(sector, flights)
    alt_sat = compute_altitude_layer_saturation(sector, flights)
    arr_dep_ratio = compute_arrival_departure_ratio(sector, flights)

    trend_5m = 0.0
    trend_15m = 0.0
    rolling_severity_15m = 0.0
    peak_severity_1h = 0.0
    if temporal_state:
        trend_5m = temporal_state.get('trend_5m', 0.0)
        trend_15m = temporal_state.get('trend_15m', 0.0)
        rolling_severity_15m = temporal_state.get('rolling_avg_15m', 0.0)
        peak_severity_1h = temporal_state.get('peak_severity_1h', 0.0)

    features = {
        'hour': float(hour),
        'hour_sin': hour_sin,
        'hour_cos': hour_cos,
        'day_of_week': float(day_of_week),
        'traffic_count': float(traffic),
        'traffic_density': round(density, 4),
        'weather_severity': weather,
        'runway_count': float(sector.get('runway_count', 2)),
        'capacity_pct': capacity,
        'recent_disruptions': disruptions,
        'is_hub': float(sector.get('is_hub', 0)),
        'geopolitical_risk': float(sector.get('geopolitical_risk', 0)),
        'wind_speed': wind,
        'visibility': vis,
        'speed_variance': speed_var,
        'heading_entropy': heading_ent,
        'altitude_layer_saturation': alt_sat,
        'arrival_vs_departure_ratio': arr_dep_ratio,
        'trend_5m': trend_5m,
        'trend_15m': trend_15m,
        'rolling_severity_15m': rolling_severity_15m,
        'peak_severity_1h': peak_severity_1h,
    }

    return features


def compute_data_quality(sector: Dict, flights: List[Dict]) -> Dict[str, Any]:
    sector_flights = get_sector_flights(sector, flights)
    total = len(sector_flights)
    if total == 0:
        return {
            'live_pct': 0.0,
            'inferred_pct': 100.0,
            'flight_count': 0,
            'with_live_tracking': 0,
            'quality_grade': 'no_data',
        }

    with_tracking = sum(1 for f in sector_flights if f.get('live_tracking', False))
    live_pct = round(with_tracking / total * 100.0, 1)

    with_speed = sum(1 for f in sector_flights if f.get('speed', 0) > 0)
    with_altitude = sum(1 for f in sector_flights
                        if f.get('altitude', 0) > 0 and not f.get('is_ground', True))
    with_heading = sum(1 for f in sector_flights if f.get('heading') is not None)

    completeness = 0.0
    if total > 0:
        completeness = (with_speed + with_altitude + with_heading) / (3 * total) * 100.0

    if live_pct >= 80 and completeness >= 70:
        grade = 'high'
    elif live_pct >= 40 or completeness >= 50:
        grade = 'medium'
    elif total > 0:
        grade = 'low'
    else:
        grade = 'no_data'

    return {
        'live_pct': live_pct,
        'inferred_pct': round(100.0 - live_pct, 1),
        'flight_count': total,
        'with_live_tracking': with_tracking,
        'telemetry_completeness': round(completeness, 1),
        'quality_grade': grade,
    }
