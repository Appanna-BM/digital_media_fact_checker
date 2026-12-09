import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

ARTICLES_FILE = os.path.join(DATA_DIR, "articles.jsonl")
CLUSTERS_FILE = os.path.join(DATA_DIR, "clusters.jsonl")
PROPAGATION_FILE = os.path.join(DATA_DIR, "propagation.jsonl")
GROUND_TRUTH_FILE = os.path.join(DATA_DIR, "ground_truth.json")

SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")

# Configurable cosine similarity threshold for grouping candidate claims
# Calibrated at 0.35 for cross-outlet news feeds using hybrid word + character n-gram TF-IDF
SIMILARITY_THRESHOLD = 0.35

# Window in hours for Propagation Velocity metric
PROPAGATION_WINDOW_HOURS = 6

# Flask secret key for session / flash messages
SECRET_KEY = os.environ.get("FACT_CHECKER_SECRET_KEY", "digital-media-fact-checker-dev-key")
