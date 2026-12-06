import json
import os

import config
from analysis.similarity import compute_text_similarity


class MetricsAnalyzer:
    """Calculates the six evaluation metrics dynamically from processed data."""

    def __init__(self, ground_truth_path=None):
        self.ground_truth_path = ground_truth_path or config.GROUND_TRUTH_FILE

    def _load_ground_truth(self):
        if not self.ground_truth_path or not os.path.exists(self.ground_truth_path):
            return None
        try:
            with open(self.ground_truth_path, "r", encoding="utf-8") as file:
                data = json.load(file)
            if isinstance(data, dict) and data:
                return data
        except Exception:
            return None
        return None

    def compute_source_attribution_accuracy(self, propagations):
        """
        Metric 1: Correctly Identified Patient-Zero URLs / Ground Truth * 100.
        Reports 'Ground truth unavailable' when no ground truth dataset exists.
        """
        ground_truth = self._load_ground_truth()
        if not ground_truth:
            return {
                "name": "Source Attribution Accuracy",
                "formula": "Correctly Identified Patient-Zero URLs / Ground Truth × 100",
                "value": None,
                "display": "Ground truth unavailable",
                "detail": "No ground-truth origin mapping file is loaded.",
            }

        total_gt = len(ground_truth)
        correct = 0
        for prop in propagations:
            cid = prop.get("cluster_id")
            predicted_url = (prop.get("potential_patient_zero_url") or "").strip()
            expected_url = (ground_truth.get(cid) or "").strip()
            if expected_url and predicted_url == expected_url:
                correct += 1

        accuracy = round((correct / total_gt) * 100.0, 2) if total_gt > 0 else 0.0
        return {
            "name": "Source Attribution Accuracy",
            "formula": "Correctly Identified Patient-Zero URLs / Ground Truth × 100",
            "value": accuracy,
            "display": f"{accuracy}%",
            "detail": f"{correct} of {total_gt} cluster origins matched ground truth.",
        }

    @staticmethod
    def compute_clustering_purity(clusters):
        """
        Metric 2: Dominant Claim Articles in Cluster / Total Cluster Size.
        """
        if not clusters:
            return {
                "name": "Claim Clustering Purity",
                "formula": "Dominant Claim Articles in Cluster / Total Cluster Size",
                "value": None,
                "display": "No data available",
                "detail": "No claim clusters formed yet.",
            }

        purities = []
        for cluster in clusters:
            c_dict = cluster.to_dict() if hasattr(cluster, "to_dict") else cluster
            total_size = len(c_dict.get("articles", []))
            if total_size == 0:
                continue
            dominant = c_dict.get("dominant_claim_count")
            if dominant is None:
                dominant = total_size
            purities.append(min(dominant, total_size) / total_size)

        if not purities:
            return {
                "name": "Claim Clustering Purity",
                "formula": "Dominant Claim Articles in Cluster / Total Cluster Size",
                "value": None,
                "display": "No data available",
                "detail": "No clustered articles available.",
            }

        avg_purity = round(sum(purities) / len(purities), 4)
        return {
            "name": "Claim Clustering Purity",
            "formula": "Dominant Claim Articles in Cluster / Total Cluster Size",
            "value": avg_purity,
            "display": f"{avg_purity:.2f} ({round(avg_purity * 100, 1)}%)",
            "detail": f"Averaged across {len(purities)} claim cluster(s).",
        }

    @staticmethod
    def compute_propagation_velocity(propagations, window_hours=None):
        """
        Metric 3: Number of secondary domains republishing within 6 hours.
        """
        window_hours = window_hours or config.PROPAGATION_WINDOW_HOURS
        if not propagations:
            return {
                "name": "Propagation Velocity",
                "formula": f"Secondary domains republishing within {window_hours} hours",
                "value": 0,
                "display": "0 domains",
                "detail": "No propagation chains available yet.",
            }

        window_seconds = window_hours * 3600.0
        fast_domains = set()

        for prop in propagations:
            chain = prop.get("chain", [])
            if len(chain) < 2:
                continue
            origin_domain = chain[0].get("domain")
            for hop in chain[1:]:
                delay = hop.get("delay_from_origin_sec")
                domain = hop.get("domain")
                if delay is not None and 0 <= delay <= window_seconds:
                    if domain and domain != origin_domain:
                        fast_domains.add(domain)

        count = len(fast_domains)
        return {
            "name": "Propagation Velocity",
            "formula": f"Secondary domains republishing within {window_hours} hours",
            "value": count,
            "display": f"{count} domain(s)",
            "detail": (
                f"Unique secondary domains within {window_hours}h: {', '.join(sorted(fast_domains))}"
                if fast_domains
                else f"No secondary domains observed within {window_hours}h window."
            ),
        }

    @staticmethod
    def compute_timestamp_normalization_rate(articles, norm_stats=None):
        """
        Metric 4: Articles converted to unified UTC / Total scraped * 100.
        """
        total = len(articles)
        if total == 0:
            return {
                "name": "Timestamp Normalization Rate",
                "formula": "Articles converted to unified UTC / Total scraped × 100",
                "value": 0.0,
                "display": "0%",
                "detail": "No articles crawled yet.",
            }

        if norm_stats:
            normalized = norm_stats.get("normalized_count", 0)
            rate = norm_stats.get("normalization_rate", 0.0)
        else:
            normalized = sum(1 for a in articles if a.get("normalized_time"))
            rate = round((normalized / total) * 100.0, 2)

        return {
            "name": "Timestamp Normalization Rate",
            "formula": "Articles converted to unified UTC / Total scraped × 100",
            "value": rate,
            "display": f"{rate}%",
            "detail": f"{normalized} of {total} articles normalized to UTC.",
        }

    @staticmethod
    def compute_quote_mutation_drift(clusters, propagations):
        """
        Metric 5: 1 - CosineSimilarity(Original Quote, Syndicated Quote).
        Compares quotes between the earliest article and subsequent articles in each cluster.
        """
        if not clusters or not propagations:
            return {
                "name": "Quote Mutation Drift",
                "formula": "1 - CosineSimilarity(Original Quote, Syndicated Quote)",
                "value": None,
                "display": "No data available",
                "detail": "Requires clusters with comparable direct quotes.",
            }

        cluster_map = {}
        for c in clusters:
            c_dict = c.to_dict() if hasattr(c, "to_dict") else c
            cluster_map[c_dict.get("cluster_id")] = c_dict

        drifts = []
        for prop in propagations:
            cid = prop.get("cluster_id")
            c_dict = cluster_map.get(cid)
            if not c_dict:
                continue

            url_to_quotes = {
                a.get("url"): a.get("quotes", [])
                for a in c_dict.get("articles", [])
            }
            chain = prop.get("chain", [])
            if len(chain) < 2:
                continue

            origin_quotes = url_to_quotes.get(chain[0].get("url"), [])
            if not origin_quotes:
                continue

            for hop in chain[1:]:
                sec_quotes = url_to_quotes.get(hop.get("url"), [])
                if not sec_quotes:
                    continue
                # Pair best matching quotes to measure mutation drift on syndicated quote
                best_sim = max(
                    compute_text_similarity(oq, sq)
                    for oq in origin_quotes
                    for sq in sec_quotes
                )
                drifts.append(max(0.0, round(1.0 - best_sim, 4)))

        if not drifts:
            return {
                "name": "Quote Mutation Drift",
                "formula": "1 - CosineSimilarity(Original Quote, Syndicated Quote)",
                "value": None,
                "display": "No comparable quotes",
                "detail": "Clustered articles did not share comparable direct quotes.",
            }

        avg_drift = round(sum(drifts) / len(drifts), 4)
        return {
            "name": "Quote Mutation Drift",
            "formula": "1 - CosineSimilarity(Original Quote, Syndicated Quote)",
            "value": avg_drift,
            "display": f"{avg_drift:.4f}",
            "detail": f"Measured across {len(drifts)} original-vs-syndicated quote pair(s).",
        }

    @staticmethod
    def compute_serialization_speed(speed_value, stats=None):
        """
        Metric 6: Nodes/edges written per second to JSONL archive.
        """
        if speed_value is None:
            return {
                "name": "Graph Serialization Speed",
                "formula": "Nodes & edges written per second to JSONL archive",
                "value": None,
                "display": "No data available",
                "detail": "Crawl articles first to benchmark JSONL serialization.",
            }

        detail = "Measured live during JSONL archive serialization."
        if stats and stats.get("records_written"):
            detail = (
                f"{stats['records_written']} nodes/edges serialized in "
                f"{stats['elapsed_seconds']:.6f}s."
            )

        return {
            "name": "Graph Serialization Speed",
            "formula": "Nodes & edges written per second to JSONL archive",
            "value": speed_value,
            "display": f"{speed_value:,.0f} items/sec",
            "detail": detail,
        }

    def compute_all(self, articles, clusters, propagations, norm_stats=None, serialization_speed=None, serialization_stats=None):
        return [
            self.compute_source_attribution_accuracy(propagations),
            self.compute_clustering_purity(clusters),
            self.compute_propagation_velocity(propagations),
            self.compute_timestamp_normalization_rate(articles, norm_stats=norm_stats),
            self.compute_quote_mutation_drift(clusters, propagations),
            self.compute_serialization_speed(serialization_speed, stats=serialization_stats),
        ]
