# config.py — Central config for all modules

# === API ENDPOINTS ===
JSON_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson"
XML_URL  = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.atom"

# === FETCH SETTINGS ===
POLL_INTERVAL_SECONDS = 30      # How often to fetch new data
MAX_RETRIES           = 3       # Retry attempts on failure
RETRY_BACKOFF         = 2       # Seconds between retries (doubles each time)
REQUEST_TIMEOUT       = 10      # Seconds before request times out

# === DATABASE ===
DB_PATH = "data/earthquake.db"

# === LOGGING ===
LOG_FILE  = "logs/app.log"
LOG_LEVEL = "INFO"

# === ANOMALY DETECTION ===
MAGNITUDE_ALERT_THRESHOLD = 5.0   # Flag quakes above this magnitude
ZSCORE_THRESHOLD          = 2.5   # Z-score for outlier detection

# === BENCHMARK ===
BENCHMARK_CYCLES = 100    # How many parse cycles for benchmarking

# === PATHS ===
DATA_DIR      = "data/"
SAMPLE_JSON   = "data/sample.json"
SAMPLE_XML    = "data/sample.xml"
JSON_SCHEMA   = "validator/earthquake_schema.json"
XML_SCHEMA    = "validator/earthquake_schema.xsd"
