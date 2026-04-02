
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random
import math

SECTORS = [
    {'id': 'arabian-gulf', 'name': 'Arabian Gulf', 'base_traffic': 85, 'capacity': 100, 'lat': 25.5, 'lng': 53,
     'runway_count': 2, 'is_hub': 1, 'geopolitical_risk': 4,
     'peaks': [8, 14, 22], 'amplitudes': [0.9, 0.7, 1.0],
     'area_sq_deg': 40.0, 'climate_wx_base': 1.0},
    {'id': 'south-china-sea', 'name': 'South China Sea', 'base_traffic': 70, 'capacity': 100, 'lat': 18, 'lng': 114,
     'runway_count': 2, 'is_hub': 1, 'geopolitical_risk': 0,
     'peaks': [6, 12, 18], 'amplitudes': [0.8, 1.0, 0.7],
     'area_sq_deg': 144.0, 'climate_wx_base': 1.5},
    {'id': 'arabian-sea', 'name': 'Arabian Sea', 'base_traffic': 55, 'capacity': 100, 'lat': 18, 'lng': 65,
     'runway_count': 1, 'is_hub': 0, 'geopolitical_risk': 2,
     'peaks': [7, 15], 'amplitudes': [0.8, 0.9],
     'area_sq_deg': 300.0, 'climate_wx_base': 1.3},
    {'id': 'east-med', 'name': 'Eastern Mediterranean', 'base_traffic': 60, 'capacity': 100, 'lat': 34, 'lng': 33,
     'runway_count': 3, 'is_hub': 0, 'geopolitical_risk': 4,
     'peaks': [7, 13, 19], 'amplitudes': [0.8, 0.9, 0.6],
     'area_sq_deg': 135.0, 'climate_wx_base': 0.9},
    {'id': 'west-india', 'name': 'Western India', 'base_traffic': 45, 'capacity': 100, 'lat': 23, 'lng': 73,
     'runway_count': 3, 'is_hub': 1, 'geopolitical_risk': 0,
     'peaks': [6, 10, 18, 22], 'amplitudes': [0.7, 0.9, 1.0, 0.6],
     'area_sq_deg': 144.0, 'climate_wx_base': 1.4},
    {'id': 'north-atlantic', 'name': 'North Atlantic Track', 'base_traffic': 40, 'capacity': 100, 'lat': 50, 'lng': -30,
     'runway_count': 4, 'is_hub': 0, 'geopolitical_risk': 0,
     'peaks': [10, 22], 'amplitudes': [1.0, 0.8],
     'area_sq_deg': 1200.0, 'climate_wx_base': 1.8},
    {'id': 'east-asia', 'name': 'East Asia Approaches', 'base_traffic': 65, 'capacity': 100, 'lat': 28, 'lng': 120,
     'runway_count': 2, 'is_hub': 1, 'geopolitical_risk': 1,
     'peaks': [7, 12, 17], 'amplitudes': [0.9, 0.8, 1.0],
     'area_sq_deg': 270.0, 'climate_wx_base': 1.1},
    {'id': 'us-northeast', 'name': 'US Northeast Corridor', 'base_traffic': 50, 'capacity': 100, 'lat': 41, 'lng': -74,
     'runway_count': 7, 'is_hub': 1, 'geopolitical_risk': 0,
     'peaks': [8, 12, 17], 'amplitudes': [1.0, 0.8, 0.9],
     'area_sq_deg': 70.0, 'climate_wx_base': 1.3},
]


def _multi_peak_demand(hour, peaks, amplitudes):
    total = 0.3
    for pk, amp in zip(peaks, amplitudes):
        total += amp * 0.5 * (1.0 + np.cos(2 * np.pi * (hour - pk) / 12.0))
    return total / (1.0 + len(peaks) * 0.5)


def _generate_weather_sequence(n_hours, base_severity=1.2):
    weather = [base_severity]
    for i in range(n_hours - 1):
        prev = weather[-1]
        mean_revert = 0.25 * (base_severity - prev)
        innovation = np.random.normal(0, 0.4)
        front_chance = random.random()
        front = 0.0
        if front_chance < 0.03:
            front = np.random.uniform(1.5, 3.0)
        elif front_chance < 0.08:
            front = np.random.uniform(0.5, 1.5)
        next_val = prev + mean_revert + innovation + front
        weather.append(max(0.0, min(5.0, next_val)))
    return weather


def _generate_wind_sequence(n_hours, weather_seq, base_wind=12.0):
    wind = [base_wind]
    for i in range(n_hours - 1):
        prev = wind[-1]
        mean_revert = 0.3 * (base_wind - prev)
        wx_effect = max(0, weather_seq[min(i + 1, len(weather_seq) - 1)] - 1.5) * 2.0
        innovation = np.random.normal(0, 2.5)
        next_val = prev + mean_revert + innovation + wx_effect
        wind.append(max(2.0, min(50.0, next_val)))
    return wind


def _generate_cascade_events(n_hours, sector):
    events = np.zeros(n_hours)
    i = 0
    while i < n_hours:
        if random.random() < 0.025:
            magnitude = np.random.uniform(0.4, 2.0)
            duration = random.randint(1, 4)
            for j in range(duration):
                if i + j < n_hours:
                    decay = magnitude * np.exp(-0.5 * j)
                    events[i + j] += decay
            i += duration
        else:
            i += 1
    return events


def _generate_arrival_waves(n_hours, sector):
    waves = np.zeros(n_hours)
    if not sector['is_hub']:
        return waves

    for hour in range(n_hours):
        h_of_day = hour % 24
        for pk in sector['peaks']:
            dist = min(abs(h_of_day - pk), 24 - abs(h_of_day - pk))
            if dist <= 1 and random.random() < 0.35:
                waves[hour] = np.random.uniform(8, 25)
                break
    return waves


def generate_congestion_data(n_samples=15000):
    data = []
    sector_latent = {s['id']: np.random.uniform(-0.3, 0.3) for s in SECTORS}
    samples_per_sector = n_samples // len(SECTORS)

    for sector in SECTORS:
        n_days = max(5, samples_per_sector // 24)
        total_hours = n_days * 24

        wx_base = sector.get('climate_wx_base', 1.2)
        weather_seq = _generate_weather_sequence(total_hours, base_severity=wx_base)
        wind_seq = _generate_wind_sequence(total_hours, weather_seq)
        cascade_seq = _generate_cascade_events(total_hours, sector)
        arrival_wave_seq = _generate_arrival_waves(total_hours, sector)

        severity_history = []
        traffic_history = []

        for day in range(n_days):
            is_weekend = random.random() < (2.0 / 7.0)
            weekend_factor = 0.82 if is_weekend else 1.0
            day_of_week = random.randint(5, 6) if is_weekend else random.randint(0, 4)

            for hour in range(24):
                time_idx = day * 24 + hour

                demand = _multi_peak_demand(
                    hour, sector['peaks'], sector['amplitudes'])
                base = sector['base_traffic'] * demand * weekend_factor

                arrival_wave = arrival_wave_seq[time_idx]

                if traffic_history:
                    momentum = 0.15 * (traffic_history[-1] - base)
                else:
                    momentum = 0.0

                traffic_count = max(2, int(
                    base * random.uniform(0.75, 1.25)
                    + arrival_wave
                    + momentum
                ))
                traffic_history.append(traffic_count)

                wx_idx = min(time_idx, len(weather_seq) - 1)
                weather_severity = weather_seq[wx_idx]

                runway_count = sector['runway_count']
                if weather_severity > 3.5 and random.random() < 0.3:
                    runway_count = max(1, runway_count - 1)

                arrivals_per_runway_per_hour = 30
                max_capacity = runway_count * arrivals_per_runway_per_hour
                capacity_raw = (traffic_count / max(max_capacity, 1)) * 100.0
                capacity_pct = float(np.clip(
                    100.0 / (1.0 + np.exp(-0.08 * (capacity_raw - 60.0))),
                    0.0, 100.0))

                base_disruptions = random.choices(
                    range(11), weights=[30, 20, 15, 10, 8, 6, 4, 3, 2, 1, 1])[0]
                geo_disruptions = 0
                if sector['geopolitical_risk'] > 2:
                    geo_disruptions = random.randint(0, sector['geopolitical_risk'])
                weather_disruptions = max(0, int(weather_severity - 2)) * random.randint(0, 2)
                cascade_disruptions = cascade_seq[time_idx]
                recent_disruptions = min(10.0, float(
                    base_disruptions + geo_disruptions + weather_disruptions + cascade_disruptions))

                is_hub = sector['is_hub']
                geopolitical_risk = sector['geopolitical_risk']

                wind_speed = max(2.0, min(50.0, wind_seq[wx_idx]))

                base_vis = max(1.0, np.random.normal(8, 1.5))
                if weather_severity > 1:
                    base_vis -= weather_severity * 1.2
                if wind_speed > 25:
                    base_vis -= (wind_speed - 25) * 0.1
                visibility = max(1.0, min(10.0, base_vis))

                hour_sin = round(math.sin(2 * math.pi * hour / 24.0), 6)
                hour_cos = round(math.cos(2 * math.pi * hour / 24.0), 6)

                area = sector.get('area_sq_deg', 120.0)
                traffic_density = round(traffic_count / area, 4)

                base_speed_var = 15.0 + traffic_count * 0.15
                if weather_severity > 2:
                    base_speed_var += weather_severity * 6
                if wind_speed > 20:
                    base_speed_var += (wind_speed - 20) * 0.5
                speed_variance = max(0.0, np.random.normal(base_speed_var, 4))

                base_entropy = 0.25 + 0.35 * min(1.0, traffic_count / 100.0)
                if weather_severity > 2:
                    base_entropy += 0.12
                if geopolitical_risk > 2:
                    base_entropy += 0.08
                heading_entropy = max(0.0, min(1.0,
                    np.random.normal(base_entropy, 0.08)))

                base_alt_sat = 0.08 + 0.5 * min(1.0, traffic_count / 100.0)
                if weather_severity > 3:
                    base_alt_sat += 0.1
                altitude_layer_saturation = max(0.0, min(1.0,
                    np.random.normal(base_alt_sat, 0.06)))

                if sector['is_hub'] and hour in sector['peaks']:
                    arrival_vs_departure_ratio = np.random.normal(0.65, 0.08)
                elif arrival_wave > 5:
                    arrival_vs_departure_ratio = np.random.normal(0.7, 0.06)
                else:
                    arrival_vs_departure_ratio = np.random.normal(0.5, 0.07)
                arrival_vs_departure_ratio = max(0.0, min(1.0, arrival_vs_departure_ratio))

                if len(severity_history) >= 2:
                    trend_5m = round((severity_history[-1] - severity_history[-2]) * 0.3, 4)
                else:
                    trend_5m = 0.0
                if len(severity_history) >= 4:
                    trend_15m = round((severity_history[-1] - severity_history[-4]) * 0.1, 4)
                else:
                    trend_15m = 0.0
                if len(severity_history) >= 3:
                    rolling_severity_15m = round(float(np.mean(severity_history[-3:])), 4)
                else:
                    rolling_severity_15m = 0.0
                if severity_history:
                    peak_severity_1h = round(max(severity_history[-min(12, len(severity_history)):]), 4)
                else:
                    peak_severity_1h = 0.0

                capacity_pressure = 2.5 / (1.0 + np.exp(-0.10 * (capacity_pct - 55.0)))
                weather_impact = 0.5 * np.sqrt(max(0.0, weather_severity))
                wx_capacity_interaction = 0.06 * weather_severity * (capacity_pct / 100.0)
                geo_traffic_interaction = 0.002 * geopolitical_risk * traffic_count
                time_pressure = 0.35 * demand
                disruption_pressure = 0.04 * recent_disruptions ** 1.3
                wind_pressure = 0.25 / (1.0 + np.exp(-0.12 * (wind_speed - 28.0)))
                runway_mitigation = 0.3 * np.log1p(runway_count)
                visibility_help = 0.12 * (visibility / 10.0) ** 2
                density_pressure = 0.8 * np.tanh(traffic_density * 2.0)
                speed_var_pressure = 0.15 / (1.0 + np.exp(-0.05 * (speed_variance - 35.0)))
                entropy_pressure = 0.3 * heading_entropy ** 2
                alt_sat_pressure = 0.4 * altitude_layer_saturation
                arrival_imbalance = 0.2 * abs(arrival_vs_departure_ratio - 0.5)
                trend_pressure = 0.3 * max(0, trend_5m) + 0.15 * max(0, trend_15m)
                momentum_pressure = 0.1 * rolling_severity_15m

                severity = (
                    capacity_pressure
                    + weather_impact
                    + wx_capacity_interaction
                    + geo_traffic_interaction
                    + time_pressure
                    + disruption_pressure
                    + wind_pressure
                    + density_pressure
                    + speed_var_pressure
                    + entropy_pressure
                    + alt_sat_pressure
                    + arrival_imbalance
                    + trend_pressure
                    + momentum_pressure
                    - runway_mitigation
                    - visibility_help
                )

                severity += sector_latent[sector['id']]
                severity += cascade_seq[time_idx] * 0.5

                noise_scale = 0.10 + 0.12 * max(0.0, severity / 5.0)
                severity += np.random.normal(0, noise_scale)
                severity = max(0.0, min(5.0, severity))

                severity_history.append(severity)

                data.append({
                    'sector_id': sector['id'],
                    'hour': hour,
                    'hour_sin': hour_sin,
                    'hour_cos': hour_cos,
                    'day_of_week': float(day_of_week),
                    'traffic_count': traffic_count,
                    'traffic_density': round(traffic_density, 4),
                    'weather_severity': round(weather_severity, 2),
                    'runway_count': runway_count,
                    'capacity_pct': round(capacity_pct, 1),
                    'recent_disruptions': round(recent_disruptions, 1),
                    'is_hub': is_hub,
                    'geopolitical_risk': geopolitical_risk,
                    'wind_speed': round(wind_speed, 1),
                    'visibility': round(visibility, 1),
                    'speed_variance': round(speed_variance, 1),
                    'heading_entropy': round(heading_entropy, 4),
                    'altitude_layer_saturation': round(altitude_layer_saturation, 4),
                    'arrival_vs_departure_ratio': round(arrival_vs_departure_ratio, 4),
                    'trend_5m': round(trend_5m, 4),
                    'trend_15m': round(trend_15m, 4),
                    'rolling_severity_15m': round(rolling_severity_15m, 4),
                    'peak_severity_1h': round(peak_severity_1h, 4),
                    'severity': round(severity, 2),
                })

    df = pd.DataFrame(data)
    if len(df) > n_samples:
        df = df.sample(n=n_samples, random_state=42).reset_index(drop=True)

    return df


AIRCRAFT_TYPES = ['A380-800', 'B777-300ER', 'B787-9', 'A350-900', 'A320neo', 'B737-800', 'A330-900']
AIRLINES = ['Emirates', 'Qatar Airways', 'Etihad', 'Air India', 'British Airways',
            'Lufthansa', 'Cathay Pacific', 'Singapore Airlines', 'ANA', 'Korean Air']

def generate_health_data(n_samples=3000):
    data = []

    for _ in range(n_samples):
        aircraft_type = random.choice(AIRCRAFT_TYPES)
        age = random.randint(1, 15)
        total_hours = int(age * random.uniform(2000, 5500))
        days_since_mx = random.randint(0, 180)
        is_long_haul = 1 if aircraft_type in ['A380-800', 'B777-300ER', 'A350-900', 'B787-9'] else 0
        is_hot_climate = random.choices([0, 1], weights=[60, 40])[0]

        base_temp = 900 + age * 5 + is_hot_climate * 30
        engine_temp = np.random.normal(base_temp, 25)
        engine_vibration = max(0.1, np.random.normal(0.5 + age * 0.08 + (days_since_mx / 180) * 0.3, 0.2))
        oil_pressure = max(25, np.random.normal(48 - age * 0.8, 4))
        n1_speed = max(80, min(100, np.random.normal(93 - age * 0.3, 2)))

        hydraulic_pressure = max(2500, np.random.normal(3000 - age * 15 - is_long_haul * 50, 60))
        hydraulic_fluid = max(70, min(100, np.random.normal(95 - days_since_mx * 0.05 - age * 0.5, 3)))

        electrical_voltage = max(108, min(120, np.random.normal(115, 2)))
        electrical_load = max(30, min(95, np.random.normal(60 + is_long_haul * 10, 10)))

        risk_score = 0.0
        risk_score += max(0, (age - 5)) * 2.5
        risk_score += max(0, (total_hours - 20000)) / 1000 * 1.5
        risk_score += max(0, (days_since_mx - 60)) * 0.15
        risk_score += max(0, (engine_temp - 950)) * 0.15
        risk_score += max(0, (engine_vibration - 0.8)) * 12
        risk_score += max(0, (42 - oil_pressure)) * 1.2
        risk_score += max(0, (2900 - hydraulic_pressure)) * 0.03
        risk_score += max(0, (90 - hydraulic_fluid)) * 0.8
        risk_score += is_hot_climate * 5
        risk_score += is_long_haul * 3

        risk_score += np.random.normal(0, 3)
        risk_score = max(0, min(100, risk_score))

        fault_category = 0
        if risk_score > 30:
            engine_stress = (engine_temp - 900) / 200 + engine_vibration
            hydraulic_stress = (3100 - hydraulic_pressure) / 600 + (100 - hydraulic_fluid) / 30
            electrical_stress = abs(electrical_voltage - 115) / 7 + (electrical_load - 60) / 35
            stresses = [0, engine_stress, hydraulic_stress, electrical_stress, max(0, np.random.normal(0, 0.3))]
            if max(stresses) > 0.5:
                fault_category = stresses.index(max(stresses))

        data.append({
            'aircraft_type': aircraft_type,
            'total_flight_hours': total_hours,
            'aircraft_age_years': age,
            'days_since_maintenance': days_since_mx,
            'engine_temp_celsius': round(engine_temp, 1),
            'engine_vibration_mm_s': round(engine_vibration, 3),
            'oil_pressure_psi': round(oil_pressure, 1),
            'n1_speed_pct': round(n1_speed, 1),
            'hydraulic_pressure_psi': round(hydraulic_pressure, 1),
            'hydraulic_fluid_pct': round(hydraulic_fluid, 1),
            'electrical_voltage': round(electrical_voltage, 1),
            'electrical_load_pct': round(electrical_load, 1),
            'is_long_haul': is_long_haul,
            'is_hot_climate': is_hot_climate,
            'risk_score': round(risk_score, 1),
            'fault_category': fault_category
        })

    return pd.DataFrame(data)

if __name__ == '__main__':
    print("Generating congestion training data (22 features, temporal sequences)...")
    cong_df = generate_congestion_data(15000)
    print(f"  Shape: {cong_df.shape}")
    print(f"  Features: {list(cong_df.columns)}")
    print(f"  Severity range: {cong_df['severity'].min():.2f} - {cong_df['severity'].max():.2f}")
    print(f"  Mean severity: {cong_df['severity'].mean():.2f}")
    print(f"  Std severity: {cong_df['severity'].std():.2f}")
    print()

    print("Generating health training data...")
    health_df = generate_health_data(3000)
    print(f"  Shape: {health_df.shape}")
    print(f"  Risk score range: {health_df['risk_score'].min():.1f} - {health_df['risk_score'].max():.1f}")
    print(f"  Fault category distribution:")
    print(health_df['fault_category'].value_counts().to_string())
