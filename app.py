import json
import os
from collections import Counter
from datetime import datetime, timezone

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

import config
from analysis.clustering import ClaimClusterer
from analysis.metrics import MetricsAnalyzer
from analysis.propagation import SourceTracer
from crawler.rss_crawler import RSSAndArchiveScraper
from storage.json_store import DiffusionFileStore

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

store = DiffusionFileStore(
    file_path=config.ARTICLES_FILE,
    clusters_path=config.CLUSTERS_FILE,
    propagation_path=config.PROPAGATION_FILE,
)
scraper = RSSAndArchiveScraper()
tracer = SourceTracer()
metrics_analyzer = MetricsAnalyzer()


def get_active_threshold(override=None):
    """Return active similarity threshold from query override, saved settings.json, or config default."""
    if override is not None:
        try:
            val = max(0.05, min(0.99, float(override)))
            save_active_threshold(val)
            return val
        except (TypeError, ValueError):
            pass

    if os.path.exists(config.SETTINGS_FILE):
        try:
            with open(config.SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            val = float(data.get("similarity_threshold", config.SIMILARITY_THRESHOLD))
            return max(0.05, min(0.99, val))
        except Exception:
            pass

    return config.SIMILARITY_THRESHOLD


def save_active_threshold(value):
    os.makedirs(os.path.dirname(config.SETTINGS_FILE), exist_ok=True)
    with open(config.SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump({"similarity_threshold": round(float(value), 2)}, f)


def run_analysis_pipeline(threshold=None, benchmark_serialization=False):
    """
    Load stored articles, normalize timestamps, cluster similar claims with NumPy,
    trace propagation with Pandas, persist graph outputs, and compute dynamic stats.
    """
    active_threshold = get_active_threshold(override=threshold)
    raw_articles = store.load_articles()
    articles, norm_stats = tracer.normalize_articles(raw_articles)

    clusterer = ClaimClusterer(threshold=active_threshold)
    clusters, similarity_summary = clusterer.cluster_articles(articles)
    cluster_dicts = [c.to_dict() for c in clusters]

    propagations = tracer.trace_all(clusters)

    # Persist derived cluster and propagation records
    store.save_clusters(cluster_dicts)
    store.save_propagations(propagations)

    serialization_speed = store.last_serialization_stats.get("nodes_edges_per_sec") or None
    if benchmark_serialization and articles:
        serialization_speed = store.measure_graph_serialization_speed(
            articles, cluster_dicts, propagations
        )

    # Source distribution calculated dynamically from actual articles
    total_articles = len(articles)
    source_counts = Counter(a.get("source", "Unknown Source") for a in articles)
    source_distribution = [
        {
            "source": src,
            "count": count,
            "percentage": round((count / total_articles) * 100.0, 1) if total_articles else 0.0,
        }
        for src, count in source_counts.most_common()
    ]

    total_stat_claims = sum(len(a.get("claims", [])) for a in articles)
    total_quotes = sum(len(a.get("quotes", [])) for a in articles)
    total_claims = total_stat_claims + total_quotes

    unique_sources = len(source_counts)
    patient_zero_sources = sorted(
        {
            p.get("potential_patient_zero_source")
            for p in propagations
            if p.get("potential_patient_zero_source")
        }
    )

    # Determine latest crawl timestamp dynamically
    crawled_timestamps = [a.get("crawled_at") for a in articles if a.get("crawled_at")]
    if crawled_timestamps:
        latest_iso = max(crawled_timestamps)
        try:
            dt = datetime.fromisoformat(latest_iso.replace("Z", "+00:00"))
            last_updated = dt.astimezone(timezone.utc).strftime("%b %d, %Y • %I:%M %p UTC")
        except Exception:
            last_updated = latest_iso
    else:
        last_updated = "No crawls recorded yet"

    metrics = metrics_analyzer.compute_all(
        articles=articles,
        clusters=cluster_dicts,
        propagations=propagations,
        norm_stats=norm_stats,
        serialization_speed=serialization_speed,
        serialization_stats=store.last_serialization_stats,
    )

    return {
        "articles": articles,
        "clusters": cluster_dicts,
        "similarity_summary": similarity_summary,
        "propagations": propagations,
        "source_distribution": source_distribution,
        "metrics": metrics,
        "norm_stats": norm_stats,
        "summary": {
            "total_articles": total_articles,
            "total_claims": total_claims,
            "total_stat_claims": total_stat_claims,
            "total_quotes": total_quotes,
            "total_clusters": len(cluster_dicts),
            "total_sources": unique_sources,
            "total_patient_zero": len(patient_zero_sources),
            "patient_zero_sources": patient_zero_sources,
            "last_updated": last_updated,
        },
    }


@app.route("/")
def dashboard():
    data = run_analysis_pipeline()
    recent_articles = list(reversed(data["articles"]))[:8]
    primary_propagation = data["propagations"][0] if data["propagations"] else None

    return render_template(
        "dashboard.html",
        summary=data["summary"],
        articles=recent_articles,
        source_distribution=data["source_distribution"],
        primary_propagation=primary_propagation,
        propagations=data["propagations"],
    )


@app.route("/crawler", methods=["GET", "POST"])
def crawler_page():
    if request.method == "POST":
        action = request.form.get("action", "crawl")

        if action == "clear":
            store.clear_articles()
            flash("Cleared all stored articles, clusters, and propagation records.", "success")
            return redirect(url_for("crawler_page"))

        feed_url = (request.form.get("feed_url") or "").strip()
        limit_raw = request.form.get("limit", 10)

        try:
            limit = int(limit_raw)
        except (TypeError, ValueError):
            limit = 10

        if not feed_url:
            flash("Please enter an RSS feed URL.", "error")
            return redirect(url_for("crawler_page"))

        try:
            crawled_articles = scraper.crawl_feed(feed_url, limit=limit)
            # Normalize timestamps before saving
            for article in crawled_articles:
                article.normalized_time = tracer.normalize_timestamp(
                    article.published_time,
                    relative_times=article.relative_times,
                    reference_time=article.crawled_at,
                )

            saved_count, skipped_count = store.save_articles(crawled_articles)
            # Recompute clusters and propagation after crawl
            run_analysis_pipeline(benchmark_serialization=True)

            if saved_count == 0 and skipped_count > 0:
                flash(
                    f"No new articles saved — all {skipped_count} crawled URL(s) already exist in articles.jsonl.",
                    "success",
                )
            elif skipped_count > 0:
                flash(
                    f"Saved {saved_count} new article(s) and skipped {skipped_count} duplicate URL(s).",
                    "success",
                )
            else:
                flash(f"Successfully crawled and saved {saved_count} article(s).", "success")
        except Exception as exc:
            flash(f"Crawling failed: {exc}", "error")

        return redirect(url_for("crawler_page"))

    stored_count = len(store.load_articles())
    return render_template("crawler.html", stored_count=stored_count)


@app.route("/claims")
def claims():
    raw_articles = store.load_articles()
    articles, _ = tracer.normalize_articles(raw_articles)
    articles = list(reversed(articles))
    return render_template("claims.html", claims=articles)


@app.route("/clusters")
def clusters():
    threshold_raw = request.args.get("threshold")
    threshold = get_active_threshold(override=threshold_raw)

    data = run_analysis_pipeline(threshold=threshold)
    return render_template(
        "clusters.html",
        clusters=data["clusters"],
        similarity_summary=data["similarity_summary"],
        total_articles=data["summary"]["total_articles"],
        threshold=threshold,
    )


@app.route("/propagation")
def propagation():
    data = run_analysis_pipeline()
    return render_template(
        "propagation.html",
        propagations=data["propagations"],
        total_articles=data["summary"]["total_articles"],
    )


@app.route("/analytics")
def analytics():
    data = run_analysis_pipeline(benchmark_serialization=True)
    return render_template(
        "analytics.html",
        metrics=data["metrics"],
        summary=data["summary"],
        clusters=data["clusters"],
        source_distribution=data["source_distribution"],
    )


@app.route("/api/dashboard")
def api_dashboard():
    data = run_analysis_pipeline()
    return jsonify(
        {
            "summary": data["summary"],
            "source_distribution": data["source_distribution"],
            "recent_articles": [
                {
                    "title": a.get("title"),
                    "url": a.get("url"),
                    "source": a.get("source"),
                    "published_time": a.get("published_time"),
                    "normalized_time": a.get("normalized_time"),
                    "claims_count": len(a.get("claims", [])),
                    "quotes_count": len(a.get("quotes", [])),
                }
                for a in reversed(data["articles"])
            ][:10],
            "primary_propagation": data["propagations"][0] if data["propagations"] else None,
        }
    )


@app.route("/api/clusters")
def api_clusters():
    threshold_raw = request.args.get("threshold")
    threshold = get_active_threshold(override=threshold_raw)

    data = run_analysis_pipeline(threshold=threshold)
    return jsonify(
        {
            "threshold": threshold,
            "total_clusters": len(data["clusters"]),
            "clusters": data["clusters"],
            "top_pairs": data["similarity_summary"].get("top_pairs", []),
        }
    )


@app.route("/api/propagation")
def api_propagation():
    data = run_analysis_pipeline()
    return jsonify(
        {
            "total_chains": len(data["propagations"]),
            "propagations": data["propagations"],
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
