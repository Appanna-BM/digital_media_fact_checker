# Digital Media Fact-Checking & Claim Propagation Tracker

A Python and Flask web application that crawls RSS news feeds, extracts verifiable claim elements using regular expressions, clusters similar claims using a NumPy TF-IDF cosine similarity matrix, traces chronological spread using Pandas to identify each cluster's **Potential Patient-Zero Source**, and evaluates six dynamic pipeline metrics.

## 1. Project Overview

Misinformation and unverified claims often spread rapidly across news portals, aggregators, and blogs before fact-checkers can trace where a claim first appeared. This project automates:
- Collecting live articles from RSS feeds and web pages.
- Extracting direct quotations, statistical assertions, dates, and relative timestamps.
- Grouping recurring claims across articles via cosine similarity.
- Mapping publication timelines in UTC to estimate the earliest observed source (**Potential Patient-Zero Source**) and measure propagation delays.

All dashboard numbers, charts, clusters, timelines, and evaluation metrics are calculated dynamically from stored JSONL data—never hard-coded. When no articles have been crawled yet, the system displays `0` or `"No data available"`.

## 2. Features

- **RSS & Article Crawler (`/crawler`)**: Supports `GET` and `POST`, validates feed URLs, extracts article text with `BeautifulSoup`, deduplicates by URL, and persists records to JSONL.
- **Regex Claim Extractor (`/claims`)**: Extracts direct quotes, percentages, currency/count statistics, explicit dates, relative timestamps, and candidate claim sentences.
- **NumPy Claim Clustering (`/clusters`)**: Vectorizes candidate claims using TF-IDF, builds an $N \times N$ NumPy cosine similarity matrix, and groups matching articles using a configurable similarity threshold (`SIMILARITY_THRESHOLD = 0.65` in `config.py`).
- **Pandas Propagation Tracker (`/propagation`)**: Normalizes timestamps to UTC, sorts cluster articles chronologically, computes step-by-step propagation delays, and flags the earliest observed source as the **Potential Patient-Zero Source**.
- **Evaluation Analytics (`/analytics`)**: Computes six dynamic evaluation metrics from real data.
- **JSON API Endpoints**: `/api/dashboard`, `/api/clusters`, and `/api/propagation`.

## 3. Technologies Used

- **Backend**: Python 3.11+, Flask
- **Crawling & Parsing**: `feedparser`, `requests`, `BeautifulSoup4`
- **NLP & Numerical Analysis**: `re` (regex), `NumPy`, `Pandas`
- **Persistence**: JSONL (`articles.jsonl`, `clusters.jsonl`, `propagation.jsonl`)
- **Frontend**: HTML5, CSS3, JavaScript, Chart.js

## 4. Folder Structure

```text
digital_media_fact_checker/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── models/
│   ├── __init__.py
│   ├── article.py
│   └── claim_cluster.py
├── crawler/
│   ├── __init__.py
│   └── rss_crawler.py
├── extractor/
│   ├── __init__.py
│   └── claim_regex.py
├── analysis/
│   ├── __init__.py
│   ├── similarity.py
│   ├── clustering.py
│   ├── propagation.py
│   └── metrics.py
├── storage/
│   ├── __init__.py
│   └── json_store.py
├── data/
│   ├── articles.jsonl
│   ├── clusters.jsonl
│   └── propagation.jsonl
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── crawler.html
│   ├── claims.html
│   ├── clusters.html
│   ├── propagation.html
│   └── analytics.html
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── dashboard.js
```

## 5. Installation

1. Activate your virtual environment (or create one):
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## 6. How to Run

Start the Flask server from the project root:

```bash
python app.py
```

Then open `http://127.0.0.1:5000/` in your browser.

## 7. How to Add an RSS Feed

1. Navigate to **Crawler** (`/crawler`).
2. Enter a valid RSS/Atom feed URL, such as:
   `https://www.theguardian.com/world/rss`
3. Set **Maximum Articles** (1–50) and click **Start Crawling**.
4. Crawled articles are deduplicated by URL and saved to `data/articles.jsonl`. You can crawl multiple feeds covering overlapping news topics to form multi-source claim clusters.

## 8. How Claim Clustering Works

1. `ClaimClusterer` builds a candidate claim text for each `ArticleNode` from its title, extracted candidate claim sentences, statistical assertions, and quotes.
2. `analysis/similarity.py` normalizes text, computes TF-IDF vectors, and constructs an $N \times N$ similarity matrix in NumPy using:
   $$\text{similarity}(A, B) = \frac{A \cdot B}{\|A\|\|B\|}$$
3. Pairs whose cosine similarity meets or exceeds `SIMILARITY_THRESHOLD` (default `0.65`, adjustable in `config.py` or on the `/clusters` UI) are grouped via connected components into `ClaimCluster` objects and saved to `data/clusters.jsonl`.

## 9. How Propagation Detection Works

1. `SourceTracer` (`analysis/propagation.py`) normalizes RSS, ISO, common date strings, and relative timestamps (e.g., `"2 hours ago"`) to UTC using `pandas.to_datetime`.
2. Articles within each `ClaimCluster` are sorted chronologically in a Pandas `DataFrame`.
3. `df["ts"].diff()` calculates time deltas between consecutive publications and from the earliest article.
4. The earliest observed article/source is labeled **Potential Patient-Zero Source** (reflecting the earliest observed appearance in the crawled corpus rather than guaranteed absolute origin) and persisted to `data/propagation.jsonl`.

## 10. Explanation of the Six Metrics

1. **Source Attribution Accuracy**: `(Correctly Identified Patient-Zero URLs / Ground Truth) × 100`. Displays `"Ground truth unavailable"` unless a `data/ground_truth.json` mapping is provided.
2. **Claim Clustering Purity**: `Dominant Claim Articles in Cluster / Total Cluster Size`, averaged across all formed clusters.
3. **Propagation Velocity**: Number of unique secondary domains republishing a clustered claim within 6 hours of the earliest observed article.
4. **Timestamp Normalization Rate**: `(Articles converted to unified UTC / Total scraped) × 100`.
5. **Quote Mutation Drift**: `1 - CosineSimilarity(Original Quote, Syndicated Quote)` computed via NumPy between quotes from the potential patient-zero article and subsequent articles in the cluster.
6. **Graph Serialization Speed**: Actual nodes and edges written per second to the JSONL archive (`articles.jsonl`, `clusters.jsonl`, `propagation.jsonl`), timed with `time.perf_counter()`.
