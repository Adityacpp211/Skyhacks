"""Configuration for the Aviation Intelligence Backend."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Model paths
MODEL_DIR = os.path.join(BASE_DIR, 'saved_models')
CONGESTION_MODEL_PATH = os.path.join(MODEL_DIR, 'congestion_model.joblib')
CONGESTION_SCALER_PATH = os.path.join(MODEL_DIR, 'congestion_scaler.joblib')
HEALTH_MODEL_PATH = os.path.join(MODEL_DIR, 'health_model.joblib')
HEALTH_SCALER_PATH = os.path.join(MODEL_DIR, 'health_scaler.joblib')

# Server
PORT = 5000
DEBUG = True

# Data refresh intervals (seconds)
FLIGHT_UPDATE_INTERVAL = 3
HEALTH_UPDATE_INTERVAL = 10

# Training
CONGESTION_TRAINING_SAMPLES = 5000
HEALTH_TRAINING_SAMPLES = 3000
