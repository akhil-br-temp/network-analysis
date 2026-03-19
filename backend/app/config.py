import os
from dotenv import load_dotenv

load_dotenv()

# Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/network_analysis"
)

# Application settings
APP_NAME = "Network Traffic Anomaly Detection"
APP_VERSION = "1.0.0"
DEBUG = os.getenv("DEBUG", "True").lower() == "true"

# Anomaly detection settings
Z_SCORE_THRESHOLD = float(os.getenv("Z_SCORE_THRESHOLD", "3.0"))
WINDOW_SIZE = int(os.getenv("WINDOW_SIZE", "100"))