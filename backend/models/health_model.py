"""
Aircraft Health & Fault Prediction Model — GradientBoostingClassifier

Predicts:
- Risk score (0-100): probability of component failure in next 500 flight hours
- Fault category: which system is most likely to fail
- Recommended maintenance actions
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, mean_absolute_error, r2_score
import joblib
import os

FEATURE_COLUMNS = [
    'total_flight_hours', 'aircraft_age_years', 'days_since_maintenance',
    'engine_temp_celsius', 'engine_vibration_mm_s', 'oil_pressure_psi',
    'n1_speed_pct', 'hydraulic_pressure_psi', 'hydraulic_fluid_pct',
    'electrical_voltage', 'electrical_load_pct', 'is_long_haul', 'is_hot_climate'
]

FAULT_CATEGORIES = {
    0: 'None',
    1: 'Engine',
    2: 'Hydraulics',
    3: 'Electrical',
    4: 'Avionics'
}

MAINTENANCE_ACTIONS = {
    0: {'action': 'Continue standard operations', 'priority': 'low'},
    1: {'action': 'Schedule engine borescope inspection and turbine blade assessment', 'priority': 'high'},
    2: {'action': 'Inspect hydraulic actuators, check for drift, top up fluid', 'priority': 'medium'},
    3: {'action': 'Test electrical bus integrity, check generator output', 'priority': 'medium'},
    4: {'action': 'Run avionics diagnostic suite, update FMS software', 'priority': 'low'},
}


class HealthPredictor:
    """ML-powered aircraft health and fault prediction engine."""
    
    def __init__(self):
        self.risk_model = None       # Regressor for risk score
        self.fault_model = None      # Classifier for fault category
        self.scaler = StandardScaler()
        self.is_trained = False
        self.metrics = {}
    
    def train(self, df):
        """Train both risk score and fault category models."""
        X = df[FEATURE_COLUMNS].values
        y_risk = df['risk_score'].values
        y_fault = df['fault_category'].values
        
        # Split
        X_train, X_test, y_risk_train, y_risk_test, y_fault_train, y_fault_test = (
            train_test_split(X, y_risk, y_fault, test_size=0.2, random_state=42)
        )
        
        # Scale
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train risk score regressor
        self.risk_model = GradientBoostingRegressor(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            min_samples_split=5,
            min_samples_leaf=3,
            random_state=42
        )
        self.risk_model.fit(X_train_scaled, y_risk_train)
        
        # Train fault classifier
        self.fault_model = GradientBoostingClassifier(
            n_estimators=150,
            max_depth=5,
            learning_rate=0.1,
            min_samples_split=5,
            random_state=42
        )
        self.fault_model.fit(X_train_scaled, y_fault_train)
        
        # Evaluate risk model
        y_risk_pred = self.risk_model.predict(X_test_scaled)
        risk_r2 = r2_score(y_risk_test, y_risk_pred)
        risk_mae = mean_absolute_error(y_risk_test, y_risk_pred)
        
        # Evaluate fault classifier
        y_fault_pred = self.fault_model.predict(X_test_scaled)
        fault_accuracy = accuracy_score(y_fault_test, y_fault_pred)
        
        self.metrics = {
            'risk_model': {
                'r2_score': round(risk_r2, 4),
                'mae': round(risk_mae, 4),
            },
            'fault_model': {
                'accuracy': round(fault_accuracy, 4),
                'classification_report': classification_report(
                    y_fault_test, y_fault_pred, 
                    labels=self.fault_model.classes_,
                    target_names=[FAULT_CATEGORIES[i] for i in self.fault_model.classes_],
                    output_dict=True,
                    zero_division=0
                )
            },
            'train_samples': len(X_train),
            'test_samples': len(X_test),
            'feature_importances': {
                col: round(imp, 4)
                for col, imp in zip(FEATURE_COLUMNS, self.risk_model.feature_importances_)
            }
        }
        
        self.is_trained = True
        return self.metrics
    
    def predict(self, aircraft_data):
        """
        Predict health risk and fault probability for an aircraft.
        
        Args:
            aircraft_data: dict with sensor telemetry values
        
        Returns:
            dict with risk_score, fault_prediction, recommendations
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained.")
        
        features = np.array([[
            aircraft_data.get('total_flight_hours', 20000),
            aircraft_data.get('aircraft_age_years', 5),
            aircraft_data.get('days_since_maintenance', 30),
            aircraft_data.get('engine_temp_celsius', 920),
            aircraft_data.get('engine_vibration_mm_s', 0.5),
            aircraft_data.get('oil_pressure_psi', 48),
            aircraft_data.get('n1_speed_pct', 93),
            aircraft_data.get('hydraulic_pressure_psi', 3000),
            aircraft_data.get('hydraulic_fluid_pct', 95),
            aircraft_data.get('electrical_voltage', 115),
            aircraft_data.get('electrical_load_pct', 60),
            aircraft_data.get('is_long_haul', 0),
            aircraft_data.get('is_hot_climate', 0),
        ]])
        
        features_scaled = self.scaler.transform(features)
        
        # Predict risk score
        risk_score = float(np.clip(self.risk_model.predict(features_scaled)[0], 0, 100))
        
        # Predict fault category with probabilities
        fault_category = int(self.fault_model.predict(features_scaled)[0])
        fault_probabilities = self.fault_model.predict_proba(features_scaled)[0]
        
        # Build fault probability breakdown
        fault_breakdown = {}
        for i, prob in enumerate(fault_probabilities):
            category_idx = self.fault_model.classes_[i]
            fault_breakdown[FAULT_CATEGORIES[category_idx]] = round(float(prob) * 100, 1)
        
        # System-level health scores
        engine_health = self._compute_engine_health(aircraft_data)
        hydraulic_health = self._compute_hydraulic_health(aircraft_data)
        electrical_health = self._compute_electrical_health(aircraft_data)
        overall_health = round((engine_health + hydraulic_health + electrical_health) / 3, 1)
        
        # Generate predicted issues
        predicted_issues = self._predict_issues(aircraft_data, fault_breakdown, risk_score)
        
        # Get recommended action
        action_info = MAINTENANCE_ACTIONS.get(fault_category, MAINTENANCE_ACTIONS[0])
        
        return {
            'risk_score': round(risk_score, 1),
            'overall_health': overall_health,
            'fault_category': FAULT_CATEGORIES[fault_category],
            'fault_probabilities': fault_breakdown,
            'system_health': {
                'engine': {'health': engine_health, 'status': self._health_status(engine_health)},
                'hydraulics': {'health': hydraulic_health, 'status': self._health_status(hydraulic_health)},
                'electrical': {'health': electrical_health, 'status': self._health_status(electrical_health)},
            },
            'predicted_issues': predicted_issues,
            'recommended_action': action_info['action'],
            'action_priority': action_info['priority'],
            'confidence': round(float(max(fault_probabilities)) * 100, 1),
            'risk_label': self._risk_label(risk_score)
        }
    
    def predict_fleet(self, fleet_data):
        """Predict health for an entire fleet."""
        results = []
        for aircraft in fleet_data:
            pred = self.predict(aircraft)
            pred['registration'] = aircraft.get('registration', 'UNKNOWN')
            pred['aircraft_type'] = aircraft.get('aircraft_type', 'Unknown')
            pred['airline'] = aircraft.get('airline', 'Unknown')
            results.append(pred)
        return results
    
    def _compute_engine_health(self, data):
        temp = data.get('engine_temp_celsius', 920)
        vib = data.get('engine_vibration_mm_s', 0.5)
        oil = data.get('oil_pressure_psi', 48)
        score = 100
        score -= max(0, (temp - 950)) * 0.2
        score -= max(0, (vib - 0.8)) * 15
        score -= max(0, (42 - oil)) * 2
        return round(max(0, min(100, score)), 1)
    
    def _compute_hydraulic_health(self, data):
        pressure = data.get('hydraulic_pressure_psi', 3000)
        fluid = data.get('hydraulic_fluid_pct', 95)
        score = 100
        score -= max(0, (2900 - pressure)) * 0.05
        score -= max(0, (90 - fluid)) * 1.5
        return round(max(0, min(100, score)), 1)
    
    def _compute_electrical_health(self, data):
        voltage = data.get('electrical_voltage', 115)
        load = data.get('electrical_load_pct', 60)
        score = 100
        score -= abs(voltage - 115) * 2
        score -= max(0, (load - 80)) * 0.5
        return round(max(0, min(100, score)), 1)
    
    def _predict_issues(self, data, fault_probs, risk_score):
        issues = []
        if fault_probs.get('Engine', 0) > 15:
            issues.append({
                'system': 'Engine',
                'issue': 'Elevated turbine wear pattern detected',
                'probability': fault_probs['Engine'],
                'timeframe': '500-1000 flight hours'
            })
        if fault_probs.get('Hydraulics', 0) > 15:
            issues.append({
                'system': 'Hydraulics',
                'issue': 'Hydraulic actuator drift risk',
                'probability': fault_probs['Hydraulics'],
                'timeframe': '24-72 hours'
            })
        if fault_probs.get('Electrical', 0) > 15:
            issues.append({
                'system': 'Electrical',
                'issue': 'Bus voltage instability potential',
                'probability': fault_probs['Electrical'],
                'timeframe': 'Next 200 flight hours'
            })
        if data.get('is_hot_climate', 0) and risk_score > 20:
            issues.append({
                'system': 'Engine',
                'issue': 'Heat stress degradation on hot-climate operations',
                'probability': round(risk_score * 0.4, 1),
                'timeframe': '200-500 flight hours'
            })
        return issues
    
    def _health_status(self, health):
        if health >= 90: return 'nominal'
        if health >= 75: return 'monitor'
        if health >= 60: return 'caution'
        return 'warning'
    
    def _risk_label(self, score):
        if score >= 50: return 'Critical'
        if score >= 30: return 'High'
        if score >= 15: return 'Moderate'
        if score >= 5: return 'Low'
        return 'Minimal'
    
    def save(self, model_path, scaler_path):
        """Save models to disk."""
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        joblib.dump({'risk': self.risk_model, 'fault': self.fault_model}, model_path)
        joblib.dump(self.scaler, scaler_path)
    
    def load(self, model_path, scaler_path):
        """Load models from disk."""
        models = joblib.load(model_path)
        self.risk_model = models['risk']
        self.fault_model = models['fault']
        self.scaler = joblib.load(scaler_path)
        self.is_trained = True
