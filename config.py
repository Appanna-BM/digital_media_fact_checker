import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

ARTICLES_FILE = os.path.join(DATA_DIR, "articles.jsonl")
CLUSTERS_FILE = os.path.join(DATA_DIR, "clusters.jsonl")
PROPAGATION_FILE = os.path.join(DATA_DIR, "propagation.jsonl")
GROUND_TRUTH_FILE = os.path.join(DATA_DIR, "ground_truth.json")

# Configurable cosine similarity threshold for grouping candidate claims
SIMILARITY_THRESHOLD = 0.65

# Window in hours for Propagation Velocity metric
PROPAGATION_WINDOW_HOURS = 6

# Flask secret key for session / flash messages
SECRET_KEY = os.environ.get("FACT_CHECKER_SECRET_KEY", "digital-media-fact-checker-dev-key")
