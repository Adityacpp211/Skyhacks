"""
Congestion Prediction Model — RandomForestRegressor

Predicts airspace sector congestion severity (0-5) based on:
- Traffic volume, weather, capacity, disruptions, geopolitical risk
- Outputs 15/30/60/120 minute forecasts with confidence intervals
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import os

FEATURE_COLUMNS = [
    'hour', 'traffic_count', 'weather_severity', 'runway_count',
    'capacity_pct', 'recent_disruptions', 'is_hub', 'geopolitical_risk',
    'wind_speed', 'visibility'
]


class CongestionPredictor:
    """ML-powered congestion prediction engine."""
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.is_trained = False
        self.metrics = {}
    
    def train(self, df):
        """Train the congestion model on the provided DataFrame."""
        X = df[FEATURE_COLUMNS].values
        y = df['severity'].values
        
        # Split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train RandomForest
        self.model = RandomForestRegressor(
            n_estimators=150,
            max_depth=12,
            min_samples_split=5,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1
        )
        self.model.fit(X_train_scaled, y_train)
        
        # Evaluate
        y_pred = self.model.predict(X_test_scaled)
        self.metrics = {
            'r2_score': round(r2_score(y_test, y_pred), 4),
            'mae': round(mean_absolute_error(y_test, y_pred), 4),
            'train_samples': len(X_train),
            'test_samples': len(X_test)
        }
        
        # Feature importances
        importances = self.model.feature_importances_
        self.metrics['feature_importances'] = {
            col: round(imp, 4) 
            for col, imp in zip(FEATURE_COLUMNS, importances)
        }
        
        self.is_trained = True
        return self.metrics
    
    def predict(self, sector_data):
        """
        Predict congestion severity for a sector.
        
        Args:
            sector_data: dict with feature values
        
        Returns:
            dict with severity, confidence, and forecasts
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained. Call train() first.")
        
        features = np.array([[
            sector_data.get('hour', 12),
            sector_data.get('traffic_count', 50),
            sector_data.get('weather_severity', 0),
            sector_data.get('runway_count', 2),
            sector_data.get('capacity_pct', 50),
            sector_data.get('recent_disruptions', 0),
            sector_data.get('is_hub', 0),
            sector_data.get('geopolitical_risk', 0),
            sector_data.get('wind_speed', 10),
            sector_data.get('visibility', 8),
        ]])
        
        features_scaled = self.scaler.transform(features)
        
        # Get predictions from individual trees for confidence
        tree_predictions = np.array([
            tree.predict(features_scaled)[0] 
            for tree in self.model.estimators_
        ])
        
        severity = float(np.clip(np.mean(tree_predictions), 0, 5))
        confidence = float(1 - (np.std(tree_predictions) / 2.5))  # Normalize std to confidence
        confidence = max(0.1, min(1.0, confidence))
        
        # Generate forecasts (15/30/60/120 min) by adjusting inputs
        forecasts = []
        for minutes in [15, 30, 60, 120]:
            # Future scenarios: slight decay in severity, weather changes
            decay = 1.0 - (minutes / 600)  # Slight natural decay
            future_traffic = sector_data.get('traffic_count', 50) * (1 + np.random.normal(0, 0.05))
            future_features = features.copy()
            future_features[0][1] = future_traffic  # traffic count
            future_scaled = self.scaler.transform(future_features)
            
            future_preds = np.array([
                tree.predict(future_scaled)[0] for tree in self.model.estimators_
            ])
            future_severity = float(np.clip(np.mean(future_preds) * decay, 0, 5))
            
            forecasts.append({
                'time_minutes': minutes,
                'severity': round(future_severity, 2),
                'load_pct': round(min(100, future_severity / 5 * 100), 1),
                'confidence': round(float(1 - np.std(future_preds) / 2.5), 2)
            })
        
        return {
            'severity': round(severity, 2),
            'confidence': round(confidence, 2),
            'load_pct': round(min(100, severity / 5 * 100), 1),
            'forecasts': forecasts,
            'severity_label': self._severity_label(severity)
        }
    
    def predict_all_sectors(self, sectors_data):
        """Predict congestion for multiple sectors."""
        results = []
        for sector in sectors_data:
            prediction = self.predict(sector)
            prediction['sector_id'] = sector.get('sector_id', 'unknown')
            prediction['sector_name'] = sector.get('sector_name', 'Unknown')
            prediction['lat'] = sector.get('lat', 0)
            prediction['lng'] = sector.get('lng', 0)
            results.append(prediction)
        return results
    
    def _severity_label(self, severity):
        if severity >= 4.5: return 'Critical'
        if severity >= 3.5: return 'High'
        if severity >= 2.5: return 'Moderate'
        if severity >= 1.5: return 'Low'
        return 'Minimal'
    
    def save(self, model_path, scaler_path):
        """Save model and scaler to disk."""
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        joblib.dump(self.model, model_path)
        joblib.dump(self.scaler, scaler_path)
    
    def load(self, model_path, scaler_path):
        """Load model and scaler from disk."""
        self.model = joblib.load(model_path)
        self.scaler = joblib.load(scaler_path)
        self.is_trained = True
