
import math
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split, cross_val_score, KFold
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import os
from typing import Dict, List, Any, Optional

FEATURE_COLUMNS: List[str] = [
    'hour', 'hour_sin', 'hour_cos', 'day_of_week',
    'traffic_count', 'traffic_density',
    'weather_severity', 'runway_count', 'capacity_pct',
    'recent_disruptions', 'is_hub', 'geopolitical_risk',
    'wind_speed', 'visibility',
    'speed_variance', 'heading_entropy',
    'altitude_layer_saturation', 'arrival_vs_departure_ratio',
    'trend_5m', 'trend_15m',
    'rolling_severity_15m', 'peak_severity_1h',
]

DEFAULT_FEATURES: Dict[str, float] = {
    'hour': 12.0,
    'hour_sin': 0.0,
    'hour_cos': -1.0,
    'day_of_week': 2.0,
    'traffic_count': 50.0,
    'traffic_density': 0.5,
    'weather_severity': 0.0,
    'runway_count': 2.0,
    'capacity_pct': 50.0,
    'recent_disruptions': 0.0,
    'is_hub': 0.0,
    'geopolitical_risk': 0.0,
    'wind_speed': 10.0,
    'visibility': 8.0,
    'speed_variance': 20.0,
    'heading_entropy': 0.5,
    'altitude_layer_saturation': 0.3,
    'arrival_vs_departure_ratio': 0.5,
    'trend_5m': 0.0,
    'trend_15m': 0.0,
    'rolling_severity_15m': 0.0,
    'peak_severity_1h': 0.0,
}

RF_CONFIG = {
    'n_estimators': 200,
    'max_depth': 16,
    'min_samples_split': 4,
    'min_samples_leaf': 2,
    'random_state': 42,
    'n_jobs': -1,
}

GBR_CONFIG = {
    'n_estimators': 300,
    'max_depth': 6,
    'learning_rate': 0.08,
    'subsample': 0.85,
    'min_samples_split': 5,
    'min_samples_leaf': 3,
    'random_state': 42,
}

RIDGE_CONFIG = {
    'alpha': 1.0,
}

META_CONFIG = {
    'n_estimators': 50,
    'max_depth': 4,
    'learning_rate': 0.1,
    'random_state': 42,
}

SECTOR_PROFILES = {
    'arabian-gulf': {'peaks': [8, 14, 22], 'amplitudes': [0.9, 0.7, 1.0]},
    'south-china-sea': {'peaks': [6, 12, 18], 'amplitudes': [0.8, 1.0, 0.7]},
    'arabian-sea': {'peaks': [7, 15], 'amplitudes': [0.8, 0.9]},
    'east-med': {'peaks': [7, 13, 19], 'amplitudes': [0.8, 0.9, 0.6]},
    'west-india': {'peaks': [6, 10, 18, 22], 'amplitudes': [0.7, 0.9, 1.0, 0.6]},
    'north-atlantic': {'peaks': [10, 22], 'amplitudes': [1.0, 0.8]},
    'east-asia': {'peaks': [7, 12, 17], 'amplitudes': [0.9, 0.8, 1.0]},
    'us-northeast': {'peaks': [8, 12, 17], 'amplitudes': [1.0, 0.8, 0.9]},
}


class CongestionPredictor:

    def __init__(self) -> None:
        self.preprocessor: Optional[Pipeline] = None
        self.rf_model: Optional[RandomForestRegressor] = None
        self.gbr_model: Optional[GradientBoostingRegressor] = None
        self.ridge_model: Optional[Ridge] = None
        self.meta_model: Optional[GradientBoostingRegressor] = None
        self.is_trained: bool = False
        self.metrics: Dict[str, Any] = {}
        self._residual_std: float = 0.5

    def train(self, df: pd.DataFrame) -> Dict[str, Any]:
        X = df[FEATURE_COLUMNS].copy()
        y = df['severity'].values

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        self.preprocessor = Pipeline([
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler()),
        ])

        X_train_scaled = self.preprocessor.fit_transform(X_train)
        X_test_scaled = self.preprocessor.transform(X_test)

        self.rf_model = RandomForestRegressor(**RF_CONFIG)
        self.rf_model.fit(X_train_scaled, y_train)
        rf_pred_test = self.rf_model.predict(X_test_scaled)
        rf_r2 = round(float(r2_score(y_test, rf_pred_test)), 4)
        rf_mae = round(float(mean_absolute_error(y_test, rf_pred_test)), 4)

        self.gbr_model = GradientBoostingRegressor(**GBR_CONFIG)
        self.gbr_model.fit(X_train_scaled, y_train)
        gbr_pred_test = self.gbr_model.predict(X_test_scaled)
        gbr_r2 = round(float(r2_score(y_test, gbr_pred_test)), 4)
        gbr_mae = round(float(mean_absolute_error(y_test, gbr_pred_test)), 4)

        self.ridge_model = Ridge(**RIDGE_CONFIG)
        self.ridge_model.fit(X_train_scaled, y_train)
        ridge_pred_test = self.ridge_model.predict(X_test_scaled)
        ridge_r2 = round(float(r2_score(y_test, ridge_pred_test)), 4)
        ridge_mae = round(float(mean_absolute_error(y_test, ridge_pred_test)), 4)

        kf = KFold(n_splits=5, shuffle=True, random_state=42)
        meta_X_train = np.zeros((len(X_train_scaled), 3))

        for train_idx, val_idx in kf.split(X_train_scaled):
            kf_X_train = X_train_scaled[train_idx]
            kf_X_val = X_train_scaled[val_idx]
            kf_y_train = y_train[train_idx]

            rf_fold = RandomForestRegressor(**RF_CONFIG)
            rf_fold.fit(kf_X_train, kf_y_train)
            meta_X_train[val_idx, 0] = rf_fold.predict(kf_X_val)

            gbr_fold = GradientBoostingRegressor(**GBR_CONFIG)
            gbr_fold.fit(kf_X_train, kf_y_train)
            meta_X_train[val_idx, 1] = gbr_fold.predict(kf_X_val)

            ridge_fold = Ridge(**RIDGE_CONFIG)
            ridge_fold.fit(kf_X_train, kf_y_train)
            meta_X_train[val_idx, 2] = ridge_fold.predict(kf_X_val)

        self.meta_model = GradientBoostingRegressor(**META_CONFIG)
        self.meta_model.fit(meta_X_train, y_train)

        meta_X_test = np.column_stack([
            rf_pred_test, gbr_pred_test, ridge_pred_test
        ])
        ensemble_pred = self.meta_model.predict(meta_X_test)
        ensemble_pred = np.clip(ensemble_pred, 0.0, 5.0)

        residuals = y_test - ensemble_pred
        self._residual_std = float(np.std(residuals))

        ensemble_r2 = round(float(r2_score(y_test, ensemble_pred)), 4)
        ensemble_mae = round(float(mean_absolute_error(y_test, ensemble_pred)), 4)

        cv_scores = cross_val_score(
            self.rf_model, X_train_scaled, y_train, cv=5, scoring='r2'
        )

        importances = self.rf_model.feature_importances_
        feature_importances = {
            col: round(float(imp), 4)
            for col, imp in zip(FEATURE_COLUMNS, importances)
        }

        self.metrics = {
            'r2_score': ensemble_r2,
            'mae': ensemble_mae,
            'residual_std': round(self._residual_std, 4),
            'cv_r2_mean': round(float(np.mean(cv_scores)), 4),
            'cv_r2_std': round(float(np.std(cv_scores)), 4),
            'train_samples': len(X_train),
            'test_samples': len(X_test),
            'feature_importances': feature_importances,
            'base_models': {
                'rf': {'r2': rf_r2, 'mae': rf_mae},
                'gbr': {'r2': gbr_r2, 'mae': gbr_mae},
                'ridge': {'r2': ridge_r2, 'mae': ridge_mae},
            },
            'ensemble': {'r2': ensemble_r2, 'mae': ensemble_mae},
            'n_features': len(FEATURE_COLUMNS),
        }

        self.is_trained = True
        return self.metrics

    def _parse_features(self, sector_data: Dict[str, Any],
                        future_traffic: Optional[float] = None) -> pd.DataFrame:
        row = {}
        for col in FEATURE_COLUMNS:
            row[col] = float(sector_data.get(col, DEFAULT_FEATURES[col]))

        if future_traffic is not None:
            row['traffic_count'] = float(future_traffic)

        return pd.DataFrame([row])

    def _predict_raw(self, features_df: pd.DataFrame) -> Dict[str, Any]:
        X_scaled = self.preprocessor.transform(features_df)

        rf_pred = self.rf_model.predict(X_scaled)[0]
        gbr_pred = self.gbr_model.predict(X_scaled)[0]
        ridge_pred = self.ridge_model.predict(X_scaled)[0]

        meta_input = np.array([[rf_pred, gbr_pred, ridge_pred]])
        severity = float(np.clip(self.meta_model.predict(meta_input)[0], 0.0, 5.0))

        tree_predictions = np.array([
            tree.predict(X_scaled)[0]
            for tree in self.rf_model.estimators_
        ])

        base_preds = np.array([rf_pred, gbr_pred, ridge_pred])
        confidence = self._compute_ensemble_confidence(tree_predictions, base_preds)

        pred_std = max(float(np.std(tree_predictions)), self._residual_std * 0.5)

        lower_80 = float(np.clip(severity - 1.28 * pred_std, 0.0, 5.0))
        upper_80 = float(np.clip(severity + 1.28 * pred_std, 0.0, 5.0))
        lower_95 = float(np.clip(severity - 1.96 * pred_std, 0.0, 5.0))
        upper_95 = float(np.clip(severity + 1.96 * pred_std, 0.0, 5.0))

        return {
            'severity': severity,
            'confidence': confidence,
            'prediction_std': round(pred_std, 4),
            'intervals': {
                'p80': {'lower': round(lower_80, 2), 'upper': round(upper_80, 2)},
                'p95': {'lower': round(lower_95, 2), 'upper': round(upper_95, 2)},
            },
            'base_predictions': {
                'rf': round(rf_pred, 3),
                'gbr': round(gbr_pred, 3),
                'ridge': round(ridge_pred, 3),
            },
        }

    def predict(self, sector_data: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_trained:
            raise RuntimeError("Model not trained. Call train() first.")

        features_df = self._parse_features(sector_data)
        raw = self._predict_raw(features_df)

        forecasts = self._generate_forecasts(sector_data)

        return {
            'severity': round(raw['severity'], 2),
            'confidence': round(raw['confidence'], 2),
            'load_pct': round(min(100.0, raw['severity'] / 5.0 * 100.0), 1),
            'forecasts': forecasts,
            'severity_label': self._severity_label(raw['severity']),
            'prediction_intervals': raw['intervals'],
            'prediction_std': raw['prediction_std'],
            'base_model_predictions': raw['base_predictions'],
        }

    def predict_all_sectors(self, sectors_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        results = []
        for sector in sectors_data:
            prediction = self.predict(sector)
            prediction['sector_id'] = sector.get('sector_id', 'unknown')
            prediction['sector_name'] = sector.get('sector_name', 'Unknown')
            prediction['lat'] = float(sector.get('lat', 0.0))
            prediction['lng'] = float(sector.get('lng', 0.0))
            results.append(prediction)
        return results

    def _generate_forecasts(self, sector_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        forecasts = []
        horizons = [15, 30, 60, 120]

        for minutes in horizons:
            projected = self._project_features(sector_data, minutes)
            future_df = self._parse_features(projected)
            raw = self._predict_raw(future_df)

            horizon_factor = 1.0 + (minutes / 120.0) * 0.4
            adjusted_std = raw['prediction_std'] * horizon_factor
            lower_80 = float(np.clip(raw['severity'] - 1.28 * adjusted_std, 0.0, 5.0))
            upper_80 = float(np.clip(raw['severity'] + 1.28 * adjusted_std, 0.0, 5.0))
            lower_95 = float(np.clip(raw['severity'] - 1.96 * adjusted_std, 0.0, 5.0))
            upper_95 = float(np.clip(raw['severity'] + 1.96 * adjusted_std, 0.0, 5.0))

            forecasts.append({
                'time_minutes': minutes,
                'severity': round(raw['severity'], 2),
                'load_pct': round(min(100.0, raw['severity'] / 5.0 * 100.0), 1),
                'confidence': round(max(0.1, raw['confidence'] / horizon_factor), 2),
                'projected_traffic': round(projected['traffic_count'], 0),
                'projected_hour': round(projected['hour'], 1),
                'interval_80': {
                    'lower': round(lower_80, 2),
                    'upper': round(upper_80, 2),
                },
                'interval_95': {
                    'lower': round(lower_95, 2),
                    'upper': round(upper_95, 2),
                },
            })

        return forecasts

    def _project_features(self, current: Dict[str, Any],
                          minutes_ahead: int) -> Dict[str, Any]:
        projected = {}
        hours_ahead = minutes_ahead / 60.0
        sector_id = current.get('sector_id', '')

        current_hour = float(current.get('hour', DEFAULT_FEATURES['hour']))
        future_hour = (current_hour + hours_ahead) % 24.0
        projected['hour'] = future_hour
        projected['hour_sin'] = round(math.sin(2 * math.pi * future_hour / 24.0), 6)
        projected['hour_cos'] = round(math.cos(2 * math.pi * future_hour / 24.0), 6)

        current_dow = float(current.get('day_of_week', DEFAULT_FEATURES['day_of_week']))
        projected['day_of_week'] = (current_dow + hours_ahead / 24.0) % 7.0

        current_traffic = float(current.get('traffic_count',
                                            DEFAULT_FEATURES['traffic_count']))

        profile = SECTOR_PROFILES.get(
            sector_id, {'peaks': [8, 18], 'amplitudes': [1.0, 0.8]})

        def _multi_peak_demand(h, peaks, amplitudes):
            total = 0.3
            for pk, amp in zip(peaks, amplitudes):
                total += amp * 0.5 * (1.0 + np.cos(2 * np.pi * (h - pk) / 12.0))
            return total / (1.0 + len(peaks) * 0.5)

        demand_now = max(0.1, _multi_peak_demand(
            current_hour, profile['peaks'], profile['amplitudes']))
        demand_future = _multi_peak_demand(
            future_hour, profile['peaks'], profile['amplitudes'])
        traffic_ratio = demand_future / demand_now

        is_weekend = projected['day_of_week'] >= 5
        weekend_factor = 0.82 if is_weekend else 1.0

        projected['traffic_count'] = max(5.0, current_traffic * traffic_ratio * weekend_factor)

        current_density = float(current.get('traffic_density',
                                            DEFAULT_FEATURES['traffic_density']))
        projected['traffic_density'] = max(0.01, current_density * traffic_ratio * weekend_factor)

        capacity = float(current.get('capacity_pct', DEFAULT_FEATURES['capacity_pct']))
        projected_cap_raw = capacity * traffic_ratio
        projected['capacity_pct'] = float(np.clip(
            100.0 / (1.0 + np.exp(-0.08 * (projected_cap_raw - 60.0))),
            0.0, 100.0
        ))

        weather = float(current.get('weather_severity',
                                     DEFAULT_FEATURES['weather_severity']))
        climate_mean = 1.2
        reversion_rate = 0.25
        projected['weather_severity'] = float(np.clip(
            climate_mean + (weather - climate_mean) * np.exp(-reversion_rate * hours_ahead),
            0.0, 5.0
        ))

        disruptions = float(current.get('recent_disruptions',
                                        DEFAULT_FEATURES['recent_disruptions']))
        resolution_rate = 0.4
        new_rate = 0.3 + (projected['capacity_pct'] / 100.0) * 0.8
        projected['recent_disruptions'] = float(np.clip(
            disruptions * np.exp(-resolution_rate * hours_ahead) + new_rate * hours_ahead,
            0.0, 10.0
        ))

        geo_risk = float(current.get('geopolitical_risk',
                                     DEFAULT_FEATURES['geopolitical_risk']))
        if minutes_ahead >= 60 and geo_risk >= 3:
            escalation = 0.08 * (minutes_ahead / 60.0)
            geo_risk = min(5.0, geo_risk + escalation)
        projected['geopolitical_risk'] = geo_risk

        wind = float(current.get('wind_speed', DEFAULT_FEATURES['wind_speed']))
        wind_mean = 12.0
        wind_reversion = 0.35
        projected['wind_speed'] = float(np.clip(
            wind_mean + (wind - wind_mean) * np.exp(-wind_reversion * hours_ahead),
            2.0, 50.0
        ))

        vis = float(current.get('visibility', DEFAULT_FEATURES['visibility']))
        weather_clearing = weather - projected['weather_severity']
        vis_improvement = max(0.0, weather_clearing * 0.6)
        projected['visibility'] = float(np.clip(vis + vis_improvement, 1.0, 10.0))

        projected['runway_count'] = float(
            current.get('runway_count', DEFAULT_FEATURES['runway_count']))
        projected['is_hub'] = float(current.get('is_hub', DEFAULT_FEATURES['is_hub']))

        speed_var = float(current.get('speed_variance', DEFAULT_FEATURES['speed_variance']))
        projected['speed_variance'] = speed_var * (0.8 + 0.2 * traffic_ratio)

        heading_ent = float(current.get('heading_entropy',
                                        DEFAULT_FEATURES['heading_entropy']))
        projected['heading_entropy'] = float(np.clip(
            heading_ent * (0.9 + 0.1 * traffic_ratio), 0.0, 1.0))

        alt_sat = float(current.get('altitude_layer_saturation',
                                    DEFAULT_FEATURES['altitude_layer_saturation']))
        projected['altitude_layer_saturation'] = float(np.clip(
            alt_sat * traffic_ratio, 0.0, 1.0))

        arr_dep = float(current.get('arrival_vs_departure_ratio',
                                    DEFAULT_FEATURES['arrival_vs_departure_ratio']))
        projected['arrival_vs_departure_ratio'] = float(np.clip(
            0.5 + (arr_dep - 0.5) * np.exp(-0.3 * hours_ahead), 0.0, 1.0))

        trend_decay = np.exp(-0.5 * hours_ahead)
        projected['trend_5m'] = float(current.get('trend_5m', 0.0)) * trend_decay
        projected['trend_15m'] = float(current.get('trend_15m', 0.0)) * trend_decay
        projected['rolling_severity_15m'] = float(
            current.get('rolling_severity_15m', 0.0)) * (0.7 + 0.3 * trend_decay)
        projected['peak_severity_1h'] = float(
            current.get('peak_severity_1h', 0.0))

        return projected

    def _compute_ensemble_confidence(self, tree_predictions: np.ndarray,
                                     base_predictions: np.ndarray) -> float:
        if len(tree_predictions) <= 1:
            return 1.0

        n_bins = 10
        bin_counts, _ = np.histogram(tree_predictions,
                                     bins=n_bins, range=(0.0, 5.0))
        proportions = bin_counts.astype(float) / max(bin_counts.sum(), 1)
        entropy = -sum(p * math.log(p) for p in proportions if p > 0)
        max_entropy = math.log(n_bins)
        entropy_conf = 1.0 - (entropy / max_entropy) if max_entropy > 0 else 1.0

        base_std = float(np.std(base_predictions))
        max_base_std = 1.5
        disagreement_conf = 1.0 - min(1.0, base_std / max_base_std)

        rf_std = float(np.std(tree_predictions))
        max_rf_std = 1.0
        rf_conf = 1.0 - min(1.0, rf_std / max_rf_std)

        confidence = 0.4 * entropy_conf + 0.3 * disagreement_conf + 0.3 * rf_conf
        return round(float(max(0.1, min(1.0, confidence))), 2)

    @staticmethod
    def _severity_label(severity: float) -> str:
        if severity >= 4.5:
            return 'Critical'
        if severity >= 3.5:
            return 'High'
        if severity >= 2.5:
            return 'Moderate'
        if severity >= 1.5:
            return 'Low'
        return 'Minimal'

    @staticmethod
    def _trend_direction_label(trend: float) -> str:
        if trend > 0.1:
            return 'rising_fast'
        if trend > 0.03:
            return 'rising'
        if trend < -0.1:
            return 'falling_fast'
        if trend < -0.03:
            return 'falling'
        return 'stable'

    def save(self, model_path: str, scaler_path: str) -> None:
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        bundle = {
            'preprocessor': self.preprocessor,
            'rf_model': self.rf_model,
            'gbr_model': self.gbr_model,
            'ridge_model': self.ridge_model,
            'meta_model': self.meta_model,
            'metrics': self.metrics,
            'residual_std': self._residual_std,
            'version': 2,
        }
        joblib.dump(bundle, model_path)
        if self.preprocessor is not None:
            joblib.dump(self.preprocessor.named_steps['scaler'], scaler_path)

    def load(self, model_path: str, scaler_path: str) -> None:
        try:
            bundle = joblib.load(model_path)
        except Exception as e:
            print(f"   Failed to load model: {e}")
            self.is_trained = False
            return

        if isinstance(bundle, dict) and 'rf_model' in bundle and bundle.get('version', 0) >= 2:
            self.preprocessor = bundle['preprocessor']
            self.rf_model = bundle['rf_model']
            self.gbr_model = bundle['gbr_model']
            self.ridge_model = bundle['ridge_model']
            self.meta_model = bundle['meta_model']
            self.metrics = bundle.get('metrics', {})
            self._residual_std = bundle.get('residual_std', 0.5)

            required = [self.preprocessor, self.rf_model, self.gbr_model,
                        self.ridge_model, self.meta_model]
            if all(m is not None for m in required):
                self.is_trained = True
            else:
                print("   Incomplete model bundle -- will retrain")
                self.is_trained = False
        else:
            print("   Legacy model detected -- will retrain with new architecture")
            self.is_trained = False
