from pathlib import Path

# All scripts live in the scripts/ folder; ROOT is the project directory.
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROCESSED = DATA / "processed"
ASSETS = ROOT / "assets"
REPORTS = ROOT / "reports"
RESULTS = REPORTS

# Support both common input layouts, preferring data/train.csv.
RAW_FILE = DATA / "train.csv"
if not RAW_FILE.exists() and (DATA / "raw" / "train.csv").exists():
    RAW_FILE = DATA / "raw" / "train.csv"

# Large, row-level intermediate files are kept in data/processed.
CLEAN_FILE = PROCESSED / "03_clean_trips.csv.gz"
FEATURES_FILE = PROCESSED / "04_time_features.csv.gz"

# A one-second difference is accepted for recorded vs calculated duration.
DURATION_TOLERANCE_SECONDS = 1

# Broad illustrative NYC-area box, NOT an official city boundary.
# Used only for flags and sensitivity analysis; never a hard exclusion.
NYC_LONGITUDE = (-74.30, -73.65)
NYC_LATITUDE = (40.45, 40.95)

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday"]
COORDINATES = ["pickup_longitude", "pickup_latitude",
               "dropoff_longitude", "dropoff_latitude"]
REQUIRED_COLUMNS = [
    "id", "vendor_id", "pickup_datetime", "dropoff_datetime",
    "passenger_count", *COORDINATES, "store_and_fwd_flag", "trip_duration"
]

RANDOM_SEED = 42
PLOT_SAMPLE_SIZE = 30_000

for folder in [PROCESSED, ASSETS, REPORTS]:
    folder.mkdir(parents=True, exist_ok=True)
