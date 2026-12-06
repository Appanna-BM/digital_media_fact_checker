import json
import os
import time

import config


class DiffusionFileStore:
    """Handles safe JSONL persistence for articles, claim clusters, and propagation chains."""

    def __init__(
        self,
        file_path=None,
        clusters_path=None,
        propagation_path=None,
    ):
        self.articles_path = file_path or config.ARTICLES_FILE
        self.clusters_path = clusters_path or config.CLUSTERS_FILE
        self.propagation_path = propagation_path or config.PROPAGATION_FILE

        # Keep backward-compatible alias
        self.file_path = self.articles_path

        for path in (self.articles_path, self.clusters_path, self.propagation_path):
            directory = os.path.dirname(path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            if not os.path.exists(path):
                with open(path, "a", encoding="utf-8"):
                    pass

        self.last_serialization_stats = {
            "records_written": 0,
            "elapsed_seconds": 0.0,
            "nodes_edges_per_sec": 0.0,
        }

    @staticmethod
    def _to_serializable(item):
        return item.to_dict() if hasattr(item, "to_dict") else item

    @staticmethod
    def _read_jsonl(path):
        if not path or not os.path.exists(path):
            return []

        records = []
        with open(path, "r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    # Skip malformed JSONL lines safely
                    continue
        return records

    @staticmethod
    def _append_jsonl(path, record):
        with open(path, "a", encoding="utf-8") as file:
            json.dump(record, file, ensure_ascii=False)
            file.write("\n")

    @staticmethod
    def _write_jsonl(path, records):
        with open(path, "w", encoding="utf-8") as file:
            for record in records:
                json.dump(record, file, ensure_ascii=False)
                file.write("\n")

    def _existing_article_urls(self):
        return {
            a.get("url").strip()
            for a in self.load_articles()
            if isinstance(a, dict) and a.get("url")
        }

    def save_article(self, article):
        """
        Save a single article to articles.jsonl if its URL is not already stored.
        Returns True if saved, False if skipped as duplicate.
        """
        data = self._to_serializable(article)
        url = (data.get("url") or "").strip()

        if url and url in self._existing_article_urls():
            return False

        self._append_jsonl(self.articles_path, data)
        return True

    def save_articles(self, articles):
        """
        Save multiple articles with URL deduplication.
        Returns (saved_count, skipped_count).
        """
        existing_urls = self._existing_article_urls()
        saved = 0
        skipped = 0

        start = time.perf_counter()
        with open(self.articles_path, "a", encoding="utf-8") as file:
            for article in articles:
                data = self._to_serializable(article)
                url = (data.get("url") or "").strip()
                if url and url in existing_urls:
                    skipped += 1
                    continue
                if url:
                    existing_urls.add(url)
                json.dump(data, file, ensure_ascii=False)
                file.write("\n")
                saved += 1
        elapsed = time.perf_counter() - start

        if saved > 0 and elapsed > 0:
            self.last_serialization_stats = {
                "records_written": saved,
                "elapsed_seconds": round(elapsed, 6),
                "nodes_edges_per_sec": round(saved / elapsed, 2),
            }

        return saved, skipped

    def load_articles(self):
        return self._read_jsonl(self.articles_path)

    def save_cluster(self, cluster):
        data = self._to_serializable(cluster)
        self._append_jsonl(self.clusters_path, data)

    def save_clusters(self, clusters):
        records = [self._to_serializable(c) for c in clusters]
        start = time.perf_counter()
        self._write_jsonl(self.clusters_path, records)
        elapsed = time.perf_counter() - start
        return len(records), elapsed

    def load_clusters(self):
        return self._read_jsonl(self.clusters_path)

    def save_propagation(self, propagation):
        data = self._to_serializable(propagation)
        self._append_jsonl(self.propagation_path, data)

    def save_propagations(self, propagations):
        records = [self._to_serializable(p) for p in propagations]
        start = time.perf_counter()
        self._write_jsonl(self.propagation_path, records)
        elapsed = time.perf_counter() - start
        return len(records), elapsed

    def load_propagation(self):
        return self._read_jsonl(self.propagation_path)

    def clear_articles(self):
        self._write_jsonl(self.articles_path, [])
        self._write_jsonl(self.clusters_path, [])
        self._write_jsonl(self.propagation_path, [])

    def measure_graph_serialization_speed(self, articles, clusters, propagations):
        """
        Persist current graph artifacts (clusters + propagation) and measure
        actual nodes/edges written per second across JSONL files.
        """
        article_records = [self._to_serializable(a) for a in articles]
        cluster_records = [self._to_serializable(c) for c in clusters]
        prop_records = [self._to_serializable(p) for p in propagations]

        # Count graph nodes (articles + clusters) and edges (propagation hops)
        edge_count = sum(
            max(len(p.get("chain", [])) - 1, 0)
            for p in prop_records
            if isinstance(p, dict)
        )
        total_items = len(article_records) + len(cluster_records) + edge_count
        if total_items == 0:
            return None

        start = time.perf_counter()
        self._write_jsonl(self.clusters_path, cluster_records)
        self._write_jsonl(self.propagation_path, prop_records)
        # Serialize article records into JSONL string in memory or rewrite cleanly
        # to measure full graph serialization throughput without losing data
        self._write_jsonl(self.articles_path, article_records)
        elapsed = time.perf_counter() - start

        if elapsed <= 0:
            return None

        speed = round(total_items / elapsed, 2)
        self.last_serialization_stats = {
            "records_written": total_items,
            "elapsed_seconds": round(elapsed, 6),
            "nodes_edges_per_sec": speed,
        }
        return speed
