
import os
import json
import shutil
import hashlib
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from scipy import stats

DEFAULT_REGISTRY_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'saved_models', 'registry'
)

VALIDATION_GATES = {
    'congestion': {
        'min_r2': 0.50,
        'max_mae': 1.2,
        'min_train_samples': 1000,
        'max_degradation_pct': 15,
    },
    'health': {
        'min_r2': 0.50,
        'max_mae': 12.0,
        'min_train_samples': 500,
        'max_degradation_pct': 15,
        'min_fault_accuracy': 0.55,
    }
}

DRIFT_THRESHOLDS = {
    'psi_warning': 0.1,
    'psi_critical': 0.25,
    'ks_p_value': 0.01,
}

RETRAIN_TRIGGERS = {
    'max_age_hours': 168,
    'drift_critical_count': 2,
    'prediction_shift_pct': 20,
}

def _compute_psi(baseline: np.ndarray, current: np.ndarray,
                 n_bins: int = 10) -> float:
    edges = np.percentile(baseline, np.linspace(0, 100, n_bins + 1))
    edges[0] = -np.inf
    edges[-1] = np.inf

    base_counts = np.histogram(baseline, bins=edges)[0].astype(float)
    curr_counts = np.histogram(current, bins=edges)[0].astype(float)

    base_pct = np.clip(base_counts / base_counts.sum(), 1e-6, None)
    curr_pct = np.clip(curr_counts / curr_counts.sum(), 1e-6, None)

    psi = float(np.sum((curr_pct - base_pct) * np.log(curr_pct / base_pct)))
    return round(psi, 6)

def _compute_ks(baseline: np.ndarray, current: np.ndarray) -> Dict[str, float]:
    stat, p_value = stats.ks_2samp(baseline, current)
    return {'statistic': round(float(stat), 6), 'p_value': round(float(p_value), 6)}

class ModelVersion:

    def __init__(self, model_name: str, version: str, stage: str,
                 metrics: Dict[str, Any], metadata: Dict[str, Any]):
        self.model_name = model_name
        self.version = version
        self.stage = stage
        self.metrics = metrics
        self.metadata = metadata
        self.created_at = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            'model_name': self.model_name,
            'version': self.version,
            'stage': self.stage,
            'metrics': self.metrics,
            'metadata': self.metadata,
            'created_at': self.created_at,
        }

class ModelRegistry:

    def __init__(self, registry_dir: Optional[str] = None) -> None:
        self.registry_dir = registry_dir or DEFAULT_REGISTRY_DIR
        os.makedirs(self.registry_dir, exist_ok=True)
        self.manifest_path = os.path.join(self.registry_dir, 'manifest.json')
        self.manifest: Dict[str, Any] = self._load_manifest()

    def _load_manifest(self) -> Dict[str, Any]:
        if os.path.exists(self.manifest_path):
            with open(self.manifest_path, 'r') as f:
                return json.load(f)
        return {'models': {}, 'last_updated': None}

    def _save_manifest(self) -> None:
        self.manifest['last_updated'] = datetime.now().isoformat()
        with open(self.manifest_path, 'w') as f:
            json.dump(self.manifest, f, indent=2, default=str)

    def _next_version(self, model_name: str) -> str:
        versions = self.manifest['models'].get(model_name, {}).get('versions', {})
        if not versions:
            return '1.0.0'

        latest = sorted(versions.keys(),
                        key=lambda v: [int(x) for x in v.split('.')])[-1]
        parts = [int(x) for x in latest.split('.')]
        parts[1] += 1
        parts[2] = 0
        return '.'.join(str(p) for p in parts)

    def _version_dir(self, model_name: str, version: str) -> str:
        return os.path.join(self.registry_dir, model_name, f'v{version}')

    def register(self, model_name: str, predictor: Any,
                 metrics: Dict[str, Any],
                 train_data: Optional[pd.DataFrame] = None,
                 version: Optional[str] = None) -> Dict[str, Any]:
        version = version or self._next_version(model_name)
        vdir = self._version_dir(model_name, version)
        os.makedirs(vdir, exist_ok=True)

        model_path = os.path.join(vdir, 'model.joblib')
        scaler_path = os.path.join(vdir, 'scaler.joblib')
        predictor.save(model_path, scaler_path)

        metrics_path = os.path.join(vdir, 'metrics.json')
        with open(metrics_path, 'w') as f:
            json.dump(metrics, f, indent=2, default=str)

        baseline_stats = {}
        if train_data is not None:
            numeric_cols = train_data.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                arr = train_data[col].dropna().values
                baseline_stats[col] = {
                    'mean': round(float(np.mean(arr)), 4),
                    'std': round(float(np.std(arr)), 4),
                    'min': round(float(np.min(arr)), 4),
                    'max': round(float(np.max(arr)), 4),
                    'p25': round(float(np.percentile(arr, 25)), 4),
                    'p50': round(float(np.percentile(arr, 50)), 4),
                    'p75': round(float(np.percentile(arr, 75)), 4),
                    'histogram': np.histogram(arr, bins=20)[0].tolist(),
                    'edges': np.histogram(arr, bins=20)[1].tolist(),
                    'n_samples': len(arr),
                }
            baseline_path = os.path.join(vdir, 'baseline_stats.json')
            with open(baseline_path, 'w') as f:
                json.dump(baseline_stats, f, indent=2)

        with open(model_path, 'rb') as f:
            fingerprint = hashlib.sha256(f.read()).hexdigest()[:16]

        if model_name not in self.manifest['models']:
            self.manifest['models'][model_name] = {
                'production_version': None,
                'staging_version': None,
                'versions': {}
            }

        mv = ModelVersion(
            model_name=model_name,
            version=version,
            stage='candidate',
            metrics=metrics,
            metadata={
                'fingerprint': fingerprint,
                'train_samples': metrics.get('train_samples',
                                    len(train_data) if train_data is not None else 0),
                'artifact_path': vdir,
                'registered_at': datetime.now().isoformat(),
            }
        )
        self.manifest['models'][model_name]['versions'][version] = mv.to_dict()
        self._save_manifest()

        report = {
            'status': 'registered',
            'model_name': model_name,
            'version': version,
            'stage': 'candidate',
            'fingerprint': fingerprint,
            'artifact_path': vdir,
        }
        print(f"    Registered {model_name} v{version} (candidate) "
              f"[fingerprint: {fingerprint}]")
        return report

    def validate(self, model_name: str, version: str,
                 holdout_data: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
        models = self.manifest['models'].get(model_name, {})
        version_info = models.get('versions', {}).get(version)
        if not version_info:
            return {'passed': False, 'reason': f'Version {version} not found'}

        gates = VALIDATION_GATES.get(model_name, VALIDATION_GATES['congestion'])
        metrics = version_info['metrics']
        checks: List[Dict[str, Any]] = []

        r2 = metrics.get('r2_score', metrics.get('risk_model', {}).get('r2_score', 0))
        passed_r2 = r2 >= gates['min_r2']
        checks.append({
            'gate': 'min_r2',
            'passed': passed_r2,
            'value': r2,
            'threshold': gates['min_r2'],
        })

        mae = metrics.get('mae', metrics.get('risk_model', {}).get('mae', 999))
        passed_mae = mae <= gates['max_mae']
        checks.append({
            'gate': 'max_mae',
            'passed': passed_mae,
            'value': mae,
            'threshold': gates['max_mae'],
        })

        n = version_info.get('metadata', {}).get('train_samples', 0)
        passed_n = n >= gates['min_train_samples']
        checks.append({
            'gate': 'min_train_samples',
            'passed': passed_n,
            'value': n,
            'threshold': gates['min_train_samples'],
        })

        prod_version = models.get('production_version')
        if prod_version and prod_version != version:
            prod_info = models['versions'].get(prod_version, {})
            prod_r2 = prod_info.get('metrics', {}).get(
                'r2_score',
                prod_info.get('metrics', {}).get('risk_model', {}).get('r2_score', 0))
            if prod_r2 > 0:
                degradation = (prod_r2 - r2) / prod_r2 * 100
                passed_deg = degradation <= gates['max_degradation_pct']
                checks.append({
                    'gate': 'max_degradation_vs_production',
                    'passed': passed_deg,
                    'value': round(degradation, 2),
                    'threshold': gates['max_degradation_pct'],
                    'production_r2': prod_r2,
                })

        if model_name == 'health' and 'fault_model' in metrics:
            fault_acc = metrics['fault_model'].get('accuracy', 0)
            min_acc = gates.get('min_fault_accuracy', 0.55)
            passed_fault = fault_acc >= min_acc
            checks.append({
                'gate': 'min_fault_accuracy',
                'passed': passed_fault,
                'value': fault_acc,
                'threshold': min_acc,
            })

        if holdout_data is not None:
            holdout_report = self._run_holdout(model_name, version, holdout_data)
            checks.append({
                'gate': 'holdout_validation',
                'passed': holdout_report['passed'],
                'details': holdout_report,
            })

        all_passed = all(c['passed'] for c in checks)

        report = {
            'model_name': model_name,
            'version': version,
            'passed': all_passed,
            'checks': checks,
            'validated_at': datetime.now().isoformat(),
        }

        vdir = self._version_dir(model_name, version)
        with open(os.path.join(vdir, 'validation_report.json'), 'w') as f:
            json.dump(report, f, indent=2, default=str)

        status = ' PASSED' if all_passed else ' FAILED'
        failed = [c['gate'] for c in checks if not c['passed']]
        print(f"    Validation {model_name} v{version}: {status}"
              + (f" (failed: {failed})" if failed else ""))

        return report

    def _run_holdout(self, model_name: str, version: str,
                     holdout: pd.DataFrame) -> Dict[str, Any]:
        vdir = self._version_dir(model_name, version)
        model_path = os.path.join(vdir, 'model.joblib')
        scaler_path = os.path.join(vdir, 'scaler.joblib')

        if model_name == 'congestion':
            from models.congestion_model import CongestionPredictor, FEATURE_COLUMNS
            pred = CongestionPredictor()
            pred.load(model_path, scaler_path)
            if not pred.is_trained:
                return {'passed': False, 'reason': 'Legacy model cannot be validated'}
            X = holdout[FEATURE_COLUMNS]
            y_true = holdout['severity'].values
            X_scaled = pred.preprocessor.transform(X)
            rf_preds = pred.rf_model.predict(X_scaled)
            gbr_preds = pred.gbr_model.predict(X_scaled)
            ridge_preds = pred.ridge_model.predict(X_scaled)
            import numpy as _np
            meta_input = _np.column_stack([rf_preds, gbr_preds, ridge_preds])
            y_pred = _np.clip(pred.meta_model.predict(meta_input), 0.0, 5.0)
            from sklearn.metrics import r2_score, mean_absolute_error
            r2 = float(r2_score(y_true, y_pred))
            mae = float(mean_absolute_error(y_true, y_pred))
            passed = r2 >= VALIDATION_GATES['congestion']['min_r2'] * 0.9
            return {'passed': passed, 'holdout_r2': round(r2, 4),
                    'holdout_mae': round(mae, 4), 'holdout_n': len(holdout)}
        else:
            from models.health_model import HealthPredictor, FEATURE_COLUMNS
            pred = HealthPredictor()
            pred.load(model_path, scaler_path)
            X = holdout[FEATURE_COLUMNS]
            y_true = holdout['risk_score'].values
            y_pred = pred.risk_pipeline.predict(X)
            from sklearn.metrics import r2_score, mean_absolute_error
            r2 = float(r2_score(y_true, y_pred))
            mae = float(mean_absolute_error(y_true, y_pred))
            passed = r2 >= VALIDATION_GATES['health']['min_r2'] * 0.9
            return {'passed': passed, 'holdout_r2': round(r2, 4),
                    'holdout_mae': round(mae, 4), 'holdout_n': len(holdout)}

    def promote(self, model_name: str, version: str,
                stage: str = 'production') -> Dict[str, Any]:
        models = self.manifest['models'].get(model_name, {})
        version_info = models.get('versions', {}).get(version)
        if not version_info:
            return {'error': f'{model_name} v{version} not found'}

        vdir = self._version_dir(model_name, version)
        val_path = os.path.join(vdir, 'validation_report.json')
        if os.path.exists(val_path):
            with open(val_path) as f:
                val = json.load(f)
            if not val.get('passed', False):
                return {'error': f'v{version} did not pass validation',
                        'failed_checks': [c['gate'] for c in val.get('checks', [])
                                          if not c['passed']]}

        old_prod = models.get('production_version')
        if old_prod and old_prod != version:
            models['versions'][old_prod]['stage'] = 'archived'
            print(f"    Archived {model_name} v{old_prod}")

        version_info['stage'] = stage
        if stage == 'production':
            models['production_version'] = version
        elif stage == 'staging':
            models['staging_version'] = version

        self._save_manifest()

        self._copy_to_legacy(model_name, version)

        print(f"    Promoted {model_name} v{version} -> {stage}")
        return {'status': 'promoted', 'model_name': model_name,
                'version': version, 'stage': stage}

    def _copy_to_legacy(self, model_name: str, version: str) -> None:
        vdir = self._version_dir(model_name, version)
        from config import MODEL_DIR
        src_model = os.path.join(vdir, 'model.joblib')
        src_scaler = os.path.join(vdir, 'scaler.joblib')

        if model_name == 'congestion':
            from config import CONGESTION_MODEL_PATH, CONGESTION_SCALER_PATH
            shutil.copy2(src_model, CONGESTION_MODEL_PATH)
            shutil.copy2(src_scaler, CONGESTION_SCALER_PATH)
        elif model_name == 'health':
            from config import HEALTH_MODEL_PATH, HEALTH_SCALER_PATH
            shutil.copy2(src_model, HEALTH_MODEL_PATH)
            shutil.copy2(src_scaler, HEALTH_SCALER_PATH)

    def detect_drift(self, model_name: str,
                     current_data: pd.DataFrame) -> Dict[str, Any]:
        models = self.manifest['models'].get(model_name, {})
        prod_version = models.get('production_version')
        if not prod_version:
            return {'error': 'No production model registered'}

        vdir = self._version_dir(model_name, prod_version)
        baseline_path = os.path.join(vdir, 'baseline_stats.json')
        if not os.path.exists(baseline_path):
            return {'error': 'No baseline stats for production model'}

        with open(baseline_path) as f:
            baseline_stats = json.load(f)

        drift_report: Dict[str, Any] = {
            'model_name': model_name,
            'production_version': prod_version,
            'features': {},
            'overall_status': 'ok',
            'drifted_features': [],
            'checked_at': datetime.now().isoformat(),
        }

        critical_drift_count = 0
        for col, bstats in baseline_stats.items():
            if col not in current_data.columns:
                continue

            curr_arr = current_data[col].dropna().values
            if len(curr_arr) < 10:
                continue

            baseline_arr = np.random.normal(
                bstats['mean'], max(bstats['std'], 1e-6),
                size=bstats['n_samples']
            )

            psi = _compute_psi(baseline_arr, curr_arr)
            ks = _compute_ks(baseline_arr, curr_arr)

            if psi > DRIFT_THRESHOLDS['psi_critical']:
                feat_status = 'critical'
                critical_drift_count += 1
            elif psi > DRIFT_THRESHOLDS['psi_warning']:
                feat_status = 'warning'
            else:
                feat_status = 'ok'

            drift_report['features'][col] = {
                'psi': psi,
                'ks_statistic': ks['statistic'],
                'ks_p_value': ks['p_value'],
                'status': feat_status,
                'baseline_mean': bstats['mean'],
                'current_mean': round(float(np.mean(curr_arr)), 4),
                'shift_pct': round(abs(float(np.mean(curr_arr)) - bstats['mean'])
                                   / max(abs(bstats['mean']), 1e-6) * 100, 2),
            }

            if feat_status != 'ok':
                drift_report['drifted_features'].append(col)

        if critical_drift_count >= DRIFT_THRESHOLDS.get('drift_critical_count', 2):
            drift_report['overall_status'] = 'retrain_recommended'
        elif len(drift_report['drifted_features']) > 0:
            drift_report['overall_status'] = 'investigate'

        return drift_report

    def should_retrain(self, model_name: str,
                       current_data: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
        models = self.manifest['models'].get(model_name, {})
        prod_version = models.get('production_version')
        reasons: List[str] = []
        should = False

        if not prod_version:
            return {'should_retrain': True,
                    'reasons': ['No production model exists']}

        prod_info = models['versions'].get(prod_version, {})

        registered_at = prod_info.get('metadata', {}).get('registered_at')
        if registered_at:
            age_hours = (datetime.now() -
                         datetime.fromisoformat(registered_at)).total_seconds() / 3600
            if age_hours > RETRAIN_TRIGGERS['max_age_hours']:
                reasons.append(
                    f"Model age ({age_hours:.0f}h) exceeds "
                    f"threshold ({RETRAIN_TRIGGERS['max_age_hours']}h)")
                should = True

        if current_data is not None:
            drift = self.detect_drift(model_name, current_data)
            if drift.get('overall_status') == 'retrain_recommended':
                reasons.append(
                    f"Critical drift detected in: "
                    f"{drift.get('drifted_features', [])}")
                should = True

        if not reasons:
            reasons.append("No retraining triggers fired")

        return {
            'model_name': model_name,
            'production_version': prod_version,
            'should_retrain': should,
            'reasons': reasons,
            'checked_at': datetime.now().isoformat(),
        }

    def get_production_version(self, model_name: str) -> Optional[str]:
        return self.manifest['models'].get(model_name, {}).get('production_version')

    def get_model_history(self, model_name: str) -> List[Dict[str, Any]]:
        versions = self.manifest['models'].get(model_name, {}).get('versions', {})
        return [
            {'version': v, **info}
            for v, info in sorted(versions.items(),
                                  key=lambda x: x[1].get('created_at', ''),
                                  reverse=True)
        ]

    def get_status(self) -> Dict[str, Any]:
        status = {}
        for name, model_data in self.manifest['models'].items():
            versions = model_data.get('versions', {})
            status[name] = {
                'production_version': model_data.get('production_version'),
                'staging_version': model_data.get('staging_version'),
                'total_versions': len(versions),
                'versions': list(versions.keys()),
            }
        return status
