"""
Configuration file for the AI-Driven Precision Farming System.

Project:
AI-Driven Precision Farming System for Crop Yield Optimization

Crop:
Sugarcane

Disease classes:
Healthy
Red Rot
Rust
"""

from pathlib import Path



# PROJECT PATHS
# Main project folder
BASE_DIR = Path(__file__).resolve().parent


# DATASET SETTINGS
# Sugarcane disease image dataset
DATASET_DIR = BASE_DIR / "dataset"

# Disease model
DISEASE_MODEL_DIR = BASE_DIR / "disease" / "model"
DISEASE_MODEL_PATH = DISEASE_MODEL_DIR / "sugarcane_disease_model.keras"

# File containing class names after model training
CLASS_NAMES_PATH = DISEASE_MODEL_DIR / "class_names.json"


# SUGARCANE DISEASE CLASSES

DISEASE_CLASSES = [
    "healthy",
    "red_rot",
    "rust",
]


# Keep this also if other files use CLASS_NAMES
CLASS_NAMES = DISEASE_CLASSES

# Disease model directory
DISEASE_MODEL_DIR = BASE_DIR / "disease" / "model"

# Trained model
DISEASE_MODEL_PATH = (
    DISEASE_MODEL_DIR /
    "sugarcane_disease_model.keras"
)

# Class names file
CLASS_NAMES_PATH = (
    DISEASE_MODEL_DIR /
    "class_names.json"
)

# Names that will be shown on the dashboard
DISEASE_DISPLAY_NAMES = {
    "healthy": "Healthy",
    "red_rot": "Red Rot",
    "rust": "Rust",
}



# IMAGE / CNN SETTINGS

# Image size used by the CNN
IMAGE_WIDTH = 224
IMAGE_HEIGHT = 224

IMAGE_SIZE = (IMAGE_WIDTH, IMAGE_HEIGHT)

# Number of images processed at one time during training
BATCH_SIZE = 32

# Percentage of dataset used for validation
VALIDATION_SPLIT = 0.20

# Number of training rounds
EPOCHS = 20
RANDOM_SEED = 42
# If prediction confidence is below this value,
# the system will report Low Confidence instead of
# directly claiming a disease.
DISEASE_CONFIDENCE_THRESHOLD = 70.0



# SOIL MOISTURE SETTINGS

# ADS1115 calibration values.
#
# Current approximate sensor readings:
# Dry = 0
# Wet = 16000
#
# These values can be changed later after calibration.

MOISTURE_DRY_RAW = 0.0
MOISTURE_WET_RAW = 16000.0

# Low moisture warning threshold
MOISTURE_LOW_THRESHOLD = 30.0


# Sensor voltage information
MOISTURE_WET_VOLTAGE = 1.8


# ADS1115 SETTINGS

# I2C address of ADS1115

ADS1115_I2C_ADDRESS = 0x48

# ADS1115 channel
ADS1115_CHANNEL = 0



# MOISTURE DATA STORAGE

MOISTURE_HISTORY_FILE = (
    BASE_DIR / "moisture" / "moisture_history.csv"
)

# How often soil moisture is read
MOISTURE_READ_INTERVAL = 10



# CAMERA SETTINGS

# Latest captured image
LATEST_IMAGE_PATH = (
    BASE_DIR / "static" / "captured" / "latest.jpg"
)

# Folder for historical camera images
CAPTURED_IMAGE_DIR = (
    BASE_DIR / "static" / "captured"
)

# Automatic camera capture interval in seconds.
#
# Example:
# 4 hours = 4 * 60 * 60 = 14400 seconds
CAMERA_CAPTURE_INTERVAL = 4 * 60 * 60

# Camera image size
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720



# WEATHER SETTINGS

# Open-Meteo does not require an API key.
WEATHER_BASE_URL = "https://api.open-meteo.com/v1/forecast"

# Weather update interval in seconds.
# 15 minutes = 900 seconds
WEATHER_UPDATE_INTERVAL = 15 * 60

# Internet request timeout
WEATHER_TIMEOUT = 10


# Location


# Automatic location detection may be used later.
# If automatic location detection is unavailable,
# put your field's latitude and longitude here.
# Example:
# WEATHER_LATITUDE = 16.95
# WEATHER_LONGITUDE = 74.40
# Keep these as None for now.


WEATHER_LATITUDE = 17.0612
WEATHER_LONGITUDE = 71.2812


# Latest weather cache
WEATHER_CACHE_FILE = (
    BASE_DIR / "data" / "weather_cache.json"
)


# AI AGENT SETTINGS


# Your local AI-agent dataset
AGENT_DATASET_PATH = (
    BASE_DIR / "agent_dataset" / "agent_dataset.csv"
)

# Folder where the trained local AI agent will be saved
AGENT_MODEL_DIR = (
    BASE_DIR / "ai" / "agent_model"
)

# File used to save the trained AI agent
AGENT_MODEL_PATH = (
    AGENT_MODEL_DIR / "agent_model.joblib"
)



# CROP CONDITION SETTINGS

# Disease confidence needed before using disease
# detection strongly in condition calculation.
CONDITION_DISEASE_CONFIDENCE = 70.0

# Moisture ranges
GOOD_MOISTURE_MIN = 40.0
GOOD_MOISTURE_MAX = 80.0

MODERATE_MOISTURE_MIN = 30.0
MODERATE_MOISTURE_MAX = 85.0



# SYSTEM STATUS


SYSTEM_STATUS_FILE = (
    BASE_DIR / "data" / "system_status.json"
)



# LOGGING

LOG_DIR = BASE_DIR / "logs"

LOG_FILE = LOG_DIR / "system.log"

LOG_LEVEL = "INFO"



# FLASK DASHBOARD


FLASK_HOST = "0.0.0.0"

FLASK_PORT = 5000

FLASK_DEBUG = False

# Dashboard update interval in milliseconds.
#
# 5000 ms = 5 seconds
DASHBOARD_UPDATE_INTERVAL = 5000



# CREATE IMPORTANT DIRECTORIES


# These directories are created automatically if they
# do not already exist.

DISEASE_MODEL_DIR.mkdir(parents=True, exist_ok=True)

CAPTURED_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

AGENT_MODEL_DIR.mkdir(parents=True, exist_ok=True)

LOG_DIR.mkdir(parents=True, exist_ok=True)

SYSTEM_STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)

MOISTURE_HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)

WEATHER_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
