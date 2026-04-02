import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, classification_report, mean_absolute_error, r2_score
import joblib
import os
from typing import Dict, List, Any, Optional
import math

FEATURE_COLUMNS: List[str] = [
    'total_flight_hours', 'aircraft_age_years', 'days_since_maintenance',
    'engine_temp_celsius', 'engine_vibration_mm_s', 'oil_pressure_psi',
    'n1_speed_pct', 'hydraulic_pressure_psi', 'hydraulic_fluid_pct',
    'electrical_voltage', 'electrical_load_pct', 'is_long_haul', 'is_hot_climate'
]

FAULT_CATEGORIES: Dict[int, str] = {
    0: 'None',
    1: 'Engine',
    2: 'Hydraulics',
    3: 'Electrical',
    4: 'Avionics'
}

MAINTENANCE_ACTIONS: Dict[int, Dict[str, str]] = {
    0: {'action': 'Continue standard operations', 'priority': 'low'},
    1: {'action': 'Schedule engine borescope inspection and turbine blade assessment', 'priority': 'high'},
    2: {'action': 'Inspect hydraulic actuators, check for drift, top up fluid', 'priority': 'medium'},
    3: {'action': 'Test electrical bus integrity, check generator output', 'priority': 'medium'},
    4: {'action': 'Run avionics diagnostic suite, update FMS software', 'priority': 'low'},
}

DEFAULT_FEATURES: Dict[str, float] = {
    'total_flight_hours': 20000.0,
    'aircraft_age_years': 5.0,
    'days_since_maintenance': 30.0,
    'engine_temp_celsius': 920.0,
    'engine_vibration_mm_s': 0.5,
    'oil_pressure_psi': 48.0,
    'n1_speed_pct': 93.0,
    'hydraulic_pressure_psi': 3000.0,
    'hydraulic_fluid_pct': 95.0,
    'electrical_voltage': 115.0,
    'electrical_load_pct': 60.0,
    'is_long_haul': 0.0,
    'is_hot_climate': 0.0
}

RISK_MODEL_PARAMS = {
    'n_estimators': 200,
    'max_depth': 6,
    'learning_rate': 0.1,
    'min_samples_split': 5,
    'min_samples_leaf': 3,
    'random_state': 42
}

FAULT_MODEL_PARAMS = {
    'n_estimators': 150,
    'max_depth': 5,
    'learning_rate': 0.1,
    'min_samples_split': 5,
    'random_state': 42
}

class HealthPredictor:
    
    def __init__(self) -> None:
        self.risk_pipeline: Optional[Pipeline] = None
        self.fault_pipeline: Optional[Pipeline] = None
        self.is_trained: bool = False
        self.metrics: Dict[str, Any] = {}
    
    def train(self, df: pd.DataFrame) -> Dict[str, Any]:
        X = df[FEATURE_COLUMNS].copy()
        y_risk = df['risk_score'].values
        y_fault = df['fault_category'].values
        
        X_train, X_test, y_risk_train, y_risk_test, y_fault_train, y_fault_test = (
            train_test_split(X, y_risk, y_fault, test_size=0.2, random_state=42)
        )
        
        self.risk_pipeline = Pipeline([
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler()),
            ('gbr', GradientBoostingRegressor(**RISK_MODEL_PARAMS))
        ])
        
        self.fault_pipeline = Pipeline([
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler()),
            ('gbc', GradientBoostingClassifier(**FAULT_MODEL_PARAMS))
        ])
        
        cv_risk_scores = cross_val_score(self.risk_pipeline, X_train, y_risk_train, cv=5, scoring='r2')
        self.risk_pipeline.fit(X_train, y_risk_train)
        
        self.fault_pipeline.fit(X_train, y_fault_train)
        
        y_risk_pred = self.risk_pipeline.predict(X_test)
        risk_r2 = float(r2_score(y_risk_test, y_risk_pred))
        risk_mae = float(mean_absolute_error(y_risk_test, y_risk_pred))
        
        y_fault_pred = self.fault_pipeline.predict(X_test)
        fault_accuracy = float(accuracy_score(y_fault_test, y_fault_pred))
        
        gbc_model = self.fault_pipeline.named_steps['gbc']
        
        self.metrics = {
            'risk_model': {
                'r2_score': round(risk_r2, 4),
                'cv_r2_mean': round(float(np.mean(cv_risk_scores)), 4),
                'cv_r2_std': round(float(np.std(cv_risk_scores)), 4),
                'mae': round(risk_mae, 4),
            },
            'fault_model': {
                'accuracy': round(fault_accuracy, 4),
                'classification_report': classification_report(
                    y_fault_test, y_fault_pred, 
                    labels=gbc_model.classes_,
                    target_names=[FAULT_CATEGORIES[i] for i in gbc_model.classes_],
                    output_dict=True,
                    zero_division=0
                )
            },
            'train_samples': len(X_train),
            'test_samples': len(X_test),
            'feature_importances': {
                col: round(float(imp), 4)
                for col, imp in zip(FEATURE_COLUMNS, self.risk_pipeline.named_steps['gbr'].feature_importances_)
            }
        }
        
        self.is_trained = True
        return self.metrics
    
    def _parse_features(self, aircraft_data: Dict[str, Any]) -> pd.DataFrame:
        row = {}
        for col in FEATURE_COLUMNS:
            row[col] = float(aircraft_data.get(col, DEFAULT_FEATURES[col]))
        return pd.DataFrame([row])
        
    def _calculate_entropy_confidence(self, probabilities: np.ndarray) -> float:
        k = len(probabilities)
        if k <= 1:
            return 1.0
        
        entropy = -sum(p * math.log(p + 1e-10) for p in probabilities if p > 0)
        max_entropy = math.log(k)
        normalized_entropy = entropy / max_entropy
        
        confidence = 1.0 - normalized_entropy
        return max(0.1, min(1.0, confidence))
    
    def predict(self, aircraft_data: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_trained or self.risk_pipeline is None or self.fault_pipeline is None:
            raise RuntimeError("Model not trained.")
        
        features_df = self._parse_features(aircraft_data)
        
        risk_score = float(np.clip(self.risk_pipeline.predict(features_df)[0], 0.0, 100.0))
        
        fault_category = int(self.fault_pipeline.predict(features_df)[0])
        fault_probabilities = self.fault_pipeline.predict_proba(features_df)[0]
        
        gbc_model = self.fault_pipeline.named_steps['gbc']
        
        fault_breakdown = {}
        for i, prob in enumerate(fault_probabilities):
            category_idx = gbc_model.classes_[i]
            fault_breakdown[FAULT_CATEGORIES[category_idx]] = round(float(prob) * 100.0, 1)
        
        engine_health = self._compute_engine_health(aircraft_data)
        hydraulic_health = self._compute_hydraulic_health(aircraft_data)
        electrical_health = self._compute_electrical_health(aircraft_data)
        overall_health = round((engine_health + hydraulic_health + electrical_health) / 3.0, 1)
        
        predicted_issues = self._predict_issues(aircraft_data, fault_breakdown, risk_score)
        
        action_info = MAINTENANCE_ACTIONS.get(fault_category, MAINTENANCE_ACTIONS[0])
        
        confidence_val = self._calculate_entropy_confidence(fault_probabilities)
        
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
            'confidence': round(confidence_val * 100.0, 1),
            'risk_label': self._risk_label(risk_score)
        }
    
    def predict_fleet(self, fleet_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        results = []
        for aircraft in fleet_data:
            pred = self.predict(aircraft)
            pred['registration'] = aircraft.get('registration', 'UNKNOWN')
            pred['aircraft_type'] = aircraft.get('aircraft_type', 'Unknown')
            pred['airline'] = aircraft.get('airline', 'Unknown')
            results.append(pred)
        return results
    
    def _compute_engine_health(self, data: Dict[str, Any]) -> float:
        temp = float(data.get('engine_temp_celsius', DEFAULT_FEATURES['engine_temp_celsius']))
        vib = float(data.get('engine_vibration_mm_s', DEFAULT_FEATURES['engine_vibration_mm_s']))
        oil = float(data.get('oil_pressure_psi', DEFAULT_FEATURES['oil_pressure_psi']))
        score = 100.0
        score -= max(0.0, (temp - 950.0)) * 0.2
        score -= max(0.0, (vib - 0.8)) * 15.0
        score -= max(0.0, (42.0 - oil)) * 2.0
        return round(float(max(0.0, min(100.0, score))), 1)
    
    def _compute_hydraulic_health(self, data: Dict[str, Any]) -> float:
        pressure = float(data.get('hydraulic_pressure_psi', DEFAULT_FEATURES['hydraulic_pressure_psi']))
        fluid = float(data.get('hydraulic_fluid_pct', DEFAULT_FEATURES['hydraulic_fluid_pct']))
        score = 100.0
        score -= max(0.0, (2900.0 - pressure)) * 0.05
        score -= max(0.0, (90.0 - fluid)) * 1.5
        return round(float(max(0.0, min(100.0, score))), 1)
    
    def _compute_electrical_health(self, data: Dict[str, Any]) -> float:
        voltage = float(data.get('electrical_voltage', DEFAULT_FEATURES['electrical_voltage']))
        load = float(data.get('electrical_load_pct', DEFAULT_FEATURES['electrical_load_pct']))
        score = 100.0
        score -= abs(voltage - 115.0) * 2.0
        score -= max(0.0, (load - 80.0)) * 0.5
        return round(float(max(0.0, min(100.0, score))), 1)
    
    def _predict_issues(self, data: Dict[str, Any], fault_probs: Dict[str, float], risk_score: float) -> List[Dict[str, Any]]:
        issues = []
        if fault_probs.get('Engine', 0.0) > 15.0:
            issues.append({
                'system': 'Engine',
                'issue': 'Elevated turbine wear pattern detected',
                'probability': fault_probs['Engine'],
                'timeframe': '500-1000 flight hours'
            })
        if fault_probs.get('Hydraulics', 0.0) > 15.0:
            issues.append({
                'system': 'Hydraulics',
                'issue': 'Hydraulic actuator drift risk',
                'probability': fault_probs['Hydraulics'],
                'timeframe': '24-72 hours'
            })
        if fault_probs.get('Electrical', 0.0) > 15.0:
            issues.append({
                'system': 'Electrical',
                'issue': 'Bus voltage instability potential',
                'probability': fault_probs['Electrical'],
                'timeframe': 'Next 200 flight hours'
            })
        if float(data.get('is_hot_climate', 0.0)) > 0 and risk_score > 20.0:
            issues.append({
                'system': 'Engine',
                'issue': 'Heat stress degradation on hot-climate operations',
                'probability': round(risk_score * 0.4, 1),
                'timeframe': '200-500 flight hours'
            })
        return issues
    
    def _health_status(self, health: float) -> str:
        if health >= 90.0: return 'nominal'
        if health >= 75.0: return 'monitor'
        if health >= 60.0: return 'caution'
        return 'warning'
    
    def _risk_label(self, score: float) -> str:
        if score >= 50.0: return 'Critical'
        if score >= 30.0: return 'High'
        if score >= 15.0: return 'Moderate'
        if score >= 5.0: return 'Low'
        return 'Minimal'
    
    def save(self, model_path: str, scaler_path: str) -> None:
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        joblib.dump({'risk': self.risk_pipeline, 'fault': self.fault_pipeline}, model_path)
        if self.risk_pipeline is not None:
            joblib.dump(self.risk_pipeline.named_steps['scaler'], scaler_path)
    
    def load(self, model_path: str, scaler_path: str) -> None:
        models = joblib.load(model_path)
        self.risk_pipeline = models['risk']
        self.fault_pipeline = models['fault']
        self.is_trained = True
