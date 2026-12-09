from collections import deque

import config
from analysis.similarity import compute_similarity_matrix, compute_text_similarity
from models.claim_cluster import ClaimCluster


class ClaimClusterer:
    """Groups articles with similar claims using a NumPy cosine similarity matrix."""

    def __init__(self, threshold=None):
        self.threshold = config.SIMILARITY_THRESHOLD if threshold is None else float(threshold)

    @staticmethod
    def build_claim_text(article):
        """
        Combine title (weighted) and lead content/claims into a focused comparison string
        so unrelated sidebar/footer sentences from long articles do not dilute core claim similarity.
        """
        parts = []
        title = (article.get("title") or "").strip()
        if title:
            # Repeat title so headline claim terms carry strong weight across outlets
            parts.append(title)
            parts.append(title)

        content = (article.get("content") or "").strip()
        if content:
            parts.append(content[:260])
        else:
            candidate_claims = article.get("candidate_claims") or []
            for c in candidate_claims[:2]:
                if c and c not in parts:
                    parts.append(c)

        stats = article.get("claims") or []
        if stats:
            parts.append(" ".join(stats[:3]))

        return " ".join(parts).strip()

    @staticmethod
    def pick_representative_claim(articles):
        """Select a concise representative claim text for the cluster."""
        # Prefer a sentence with statistical assertions, else the earliest/first title
        for article in articles:
            for claim in article.get("candidate_claims") or []:
                if claim and claim != article.get("title"):
                    return claim
        for article in articles:
            if article.get("title"):
                return article["title"]
        return "Unlabeled Claim"

    def cluster_articles(self, articles):
        """
        Cluster articles whose claim similarity meets or exceeds `self.threshold`.
        Returns (clusters, similarity_summary).
        """
        if not articles:
            return [], {"threshold": self.threshold, "top_pairs": []}

        claim_texts = [self.build_claim_text(a) for a in articles]
        sim_matrix = compute_similarity_matrix(claim_texts)
        n = len(articles)

        # Collect top off-diagonal similarity pairs for transparency/diagnostics
        pairs = []
        for i in range(n):
            for j in range(i + 1, n):
                score = float(sim_matrix[i, j])
                pairs.append(
                    {
                        "article_a": articles[i].get("title", "Untitled"),
                        "article_b": articles[j].get("title", "Untitled"),
                        "source_a": articles[i].get("source", "Unknown"),
                        "source_b": articles[j].get("source", "Unknown"),
                        "similarity": round(score, 4),
                    }
                )
        pairs.sort(key=lambda p: p["similarity"], reverse=True)

        # Connected-components clustering over edges where similarity >= threshold
        visited = [False] * n
        clusters = []
        cluster_idx = 1

        for start in range(n):
            if visited[start]:
                continue

            queue = deque([start])
            visited[start] = True
            component = []

            while queue:
                curr = queue.popleft()
                component.append(curr)
                for nxt in range(n):
                    if not visited[nxt] and sim_matrix[curr, nxt] >= self.threshold:
                        visited[nxt] = True
                        queue.append(nxt)

            # Only multi-article groups represent recurring claim clusters
            if len(component) < 2:
                continue

            component_articles = [articles[idx] for idx in component]
            representative = self.pick_representative_claim(component_articles)

            pair_scores = []
            for idx_a_pos in range(len(component)):
                for idx_b_pos in range(idx_a_pos + 1, len(component)):
                    ia = component[idx_a_pos]
                    ib = component[idx_b_pos]
                    pair_scores.append(float(sim_matrix[ia, ib]))

            # Dominant claim articles: articles whose text similarity with representative >= threshold
            dominant_count = 0
            for idx in component:
                rep_sim = compute_text_similarity(claim_texts[idx], representative)
                if rep_sim >= self.threshold * 0.6 or sim_matrix[idx, component[0]] >= self.threshold:
                    dominant_count += 1

            cluster_id = f"C{cluster_idx:03d}"
            cluster = ClaimCluster(
                cluster_id=cluster_id,
                representative_claim=representative,
                similarity_scores=pair_scores,
                dominant_claim_count=dominant_count,
            )
            for article in component_articles:
                cluster.add_article(article)

            clusters.append(cluster)
            cluster_idx += 1

        return clusters, {
            "threshold": self.threshold,
            "top_pairs": pairs[:10],
        }
