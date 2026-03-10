"""
Synthetic Data Generator for Aviation Intelligence ML Models.

Generates realistic training data for:
- Congestion prediction: sector-level traffic features → severity score
- Aircraft health prediction: sensor telemetry features → fault probability
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random


# ============================================================
# CONGESTION TRAINING DATA
# ============================================================

SECTORS = [
    {'id': 'arabian-gulf', 'name': 'Arabian Gulf', 'base_traffic': 85, 'capacity': 100, 'lat': 25.5, 'lng': 53},
    {'id': 'south-china-sea', 'name': 'South China Sea', 'base_traffic': 70, 'capacity': 100, 'lat': 18, 'lng': 114},
    {'id': 'arabian-sea', 'name': 'Arabian Sea', 'base_traffic': 55, 'capacity': 100, 'lat': 18, 'lng': 65},
    {'id': 'east-med', 'name': 'Eastern Mediterranean', 'base_traffic': 60, 'capacity': 100, 'lat': 34, 'lng': 33},
    {'id': 'west-india', 'name': 'Western India', 'base_traffic': 45, 'capacity': 100, 'lat': 23, 'lng': 73},
    {'id': 'north-atlantic', 'name': 'North Atlantic Track', 'base_traffic': 40, 'capacity': 100, 'lat': 50, 'lng': -30},
    {'id': 'east-asia', 'name': 'East Asia Approaches', 'base_traffic': 65, 'capacity': 100, 'lat': 28, 'lng': 120},
    {'id': 'us-northeast', 'name': 'US Northeast Corridor', 'base_traffic': 50, 'capacity': 100, 'lat': 41, 'lng': -74},
]


def generate_congestion_data(n_samples=5000):
    """
    Generate synthetic congestion training data.
    
    Features:
    - hour: 0-23 (peak hours increase congestion)
    - traffic_count: number of flights in sector
    - weather_severity: 0-5 (0=clear, 5=extreme)
    - runway_count: 1-7 (more runways = more capacity)
    - capacity_pct: current capacity usage 0-100
    - recent_disruptions: count of recent disruptions (0-10)
    - is_hub: whether sector contains a major hub
    - geopolitical_risk: 0-5 (conflict zones)
    - wind_speed: 0-80 kts
    - visibility: 0-10 miles
    
    Target:
    - severity: 0.0 - 5.0 congestion severity score
    """
    data = []
    
    for _ in range(n_samples):
        sector = random.choice(SECTORS)
        hour = random.randint(0, 23)
        
        # Peak hours (6-10, 16-20) increase traffic
        peak_factor = 1.3 if hour in range(6, 11) or hour in range(16, 21) else 0.8
        
        traffic_count = int(sector['base_traffic'] * peak_factor * random.uniform(0.5, 1.5))
        weather_severity = random.choices([0, 1, 2, 3, 4, 5], weights=[30, 25, 20, 15, 7, 3])[0]
        runway_count = random.randint(1, 7)
        capacity_pct = min(traffic_count / sector['capacity'] * 100, 100)
        recent_disruptions = random.choices(range(11), weights=[30, 20, 15, 10, 8, 6, 4, 3, 2, 1, 1])[0]
        is_hub = 1 if sector['base_traffic'] > 60 else 0
        geopolitical_risk = random.choices([0, 1, 2, 3, 4, 5], weights=[40, 20, 15, 10, 10, 5])[0]
        wind_speed = max(0, np.random.normal(15, 12))
        visibility = max(0.5, min(10, np.random.normal(7, 3)))
        
        # Calculate severity based on realistic domain relationships
        severity = 0.0
        severity += (capacity_pct / 100) * 2.0                    # Capacity → high impact
        severity += weather_severity * 0.35                       # Weather → moderate impact
        severity += recent_disruptions * 0.15                     # Recent disruptions
        severity += geopolitical_risk * 0.2                       # Geopolitical
        severity += (1 if hour in range(6, 11) or hour in range(16, 21) else 0) * 0.3  # Peak hours
        severity -= (runway_count / 7) * 0.3                     # More runways help
        severity += (wind_speed / 80) * 0.4                      # High wind
        severity -= (visibility / 10) * 0.2                      # Better visibility helps
        
        # Add noise
        severity += np.random.normal(0, 0.2)
        severity = max(0.0, min(5.0, severity))
        
        data.append({
            'sector_id': sector['id'],
            'hour': hour,
            'traffic_count': traffic_count,
            'weather_severity': weather_severity,
            'runway_count': runway_count,
            'capacity_pct': round(capacity_pct, 1),
            'recent_disruptions': recent_disruptions,
            'is_hub': is_hub,
            'geopolitical_risk': geopolitical_risk,
            'wind_speed': round(wind_speed, 1),
            'visibility': round(visibility, 1),
            'severity': round(severity, 2)
        })
    
    return pd.DataFrame(data)


# ============================================================
# HEALTH TRAINING DATA
# ============================================================

AIRCRAFT_TYPES = ['A380-800', 'B777-300ER', 'B787-9', 'A350-900', 'A320neo', 'B737-800', 'A330-900']
AIRLINES = ['Emirates', 'Qatar Airways', 'Etihad', 'Air India', 'British Airways', 
            'Lufthansa', 'Cathay Pacific', 'Singapore Airlines', 'ANA', 'Korean Air']


def generate_health_data(n_samples=3000):
    """
    Generate synthetic aircraft health training data.
    
    Features:
    - total_flight_hours: 1000-60000
    - aircraft_age_years: 1-15
    - days_since_maintenance: 0-180
    - engine_temp_celsius: 800-1100
    - engine_vibration: 0.1-3.0 (mm/s)  
    - oil_pressure_psi: 25-60
    - n1_speed_pct: 80-100
    - hydraulic_pressure_psi: 2500-3200
    - hydraulic_fluid_pct: 70-100
    - electrical_voltage: 108-120
    - electrical_load_pct: 30-95
    - is_long_haul: 0/1
    - is_hot_climate: 0/1 (operates in ME/tropical)
    
    Targets:
    - risk_score: 0-100 probability of fault in next 500 flight hours
    - fault_category: 0=none, 1=engine, 2=hydraulic, 3=electrical, 4=avionics
    """
    data = []
    
    for _ in range(n_samples):
        aircraft_type = random.choice(AIRCRAFT_TYPES)
        age = random.randint(1, 15)
        total_hours = int(age * random.uniform(2000, 5500))
        days_since_mx = random.randint(0, 180)
        is_long_haul = 1 if aircraft_type in ['A380-800', 'B777-300ER', 'A350-900', 'B787-9'] else 0
        is_hot_climate = random.choices([0, 1], weights=[60, 40])[0]
        
        # Engine telemetry - older/hotter = higher temps
        base_temp = 900 + age * 5 + is_hot_climate * 30
        engine_temp = np.random.normal(base_temp, 25)
        engine_vibration = max(0.1, np.random.normal(0.5 + age * 0.08 + (days_since_mx / 180) * 0.3, 0.2))
        oil_pressure = max(25, np.random.normal(48 - age * 0.8, 4))
        n1_speed = max(80, min(100, np.random.normal(93 - age * 0.3, 2)))
        
        # Hydraulics
        hydraulic_pressure = max(2500, np.random.normal(3000 - age * 15 - is_long_haul * 50, 60))
        hydraulic_fluid = max(70, min(100, np.random.normal(95 - days_since_mx * 0.05 - age * 0.5, 3)))
        
        # Electrical
        electrical_voltage = max(108, min(120, np.random.normal(115, 2)))
        electrical_load = max(30, min(95, np.random.normal(60 + is_long_haul * 10, 10)))
        
        # Calculate risk score based on domain knowledge
        risk_score = 0.0
        risk_score += max(0, (age - 5)) * 2.5                      # Age > 5 years
        risk_score += max(0, (total_hours - 20000)) / 1000 * 1.5   # High flight hours
        risk_score += max(0, (days_since_mx - 60)) * 0.15          # Days since maintenance
        risk_score += max(0, (engine_temp - 950)) * 0.15           # High engine temp
        risk_score += max(0, (engine_vibration - 0.8)) * 12        # High vibration
        risk_score += max(0, (42 - oil_pressure)) * 1.2            # Low oil pressure
        risk_score += max(0, (2900 - hydraulic_pressure)) * 0.03   # Low hydraulic pressure
        risk_score += max(0, (90 - hydraulic_fluid)) * 0.8         # Low hydraulic fluid
        risk_score += is_hot_climate * 5                            # Hot climate stress
        risk_score += is_long_haul * 3                              # Long-haul stress
        
        # Add noise
        risk_score += np.random.normal(0, 3)
        risk_score = max(0, min(100, risk_score))
        
        # Determine fault category based on which system is most stressed
        fault_category = 0  # none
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
    print("Generating congestion training data...")
    cong_df = generate_congestion_data(5000)
    print(f"  Shape: {cong_df.shape}")
    print(f"  Severity range: {cong_df['severity'].min():.2f} - {cong_df['severity'].max():.2f}")
    print(f"  Mean severity: {cong_df['severity'].mean():.2f}")
    print()
    
    print("Generating health training data...")
    health_df = generate_health_data(3000)
    print(f"  Shape: {health_df.shape}")
    print(f"  Risk score range: {health_df['risk_score'].min():.1f} - {health_df['risk_score'].max():.1f}")
    print(f"  Fault category distribution:")
    print(health_df['fault_category'].value_counts().to_string())
