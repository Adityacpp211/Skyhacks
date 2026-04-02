import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_DIR = os.path.join(BASE_DIR, 'saved_models')
REGISTRY_DIR = os.path.join(MODEL_DIR, 'registry')
CONGESTION_MODEL_PATH = os.path.join(MODEL_DIR, 'congestion_model.joblib')
CONGESTION_SCALER_PATH = os.path.join(MODEL_DIR, 'congestion_scaler.joblib')
HEALTH_MODEL_PATH = os.path.join(MODEL_DIR, 'health_model.joblib')
HEALTH_SCALER_PATH = os.path.join(MODEL_DIR, 'health_scaler.joblib')

PORT = 5000
DEBUG = True

FLIGHT_UPDATE_INTERVAL = 3
HEALTH_UPDATE_INTERVAL = 10

CONGESTION_TRAINING_SAMPLES = 15000
HEALTH_TRAINING_SAMPLES = 3000

RETRAIN_MAX_AGE_HOURS = 168
DRIFT_PSI_WARNING = 0.1
DRIFT_PSI_CRITICAL = 0.25
HOLDOUT_FRACTION = 0.15

AVIATIONSTACK_API_KEY = '7e65df3c8b3e08d7b200447f518af6e4'
AVIATIONSTACK_BASE_URL = 'http://api.aviationstack.com/v1'
FLIGHT_CACHE_TTL = 300
