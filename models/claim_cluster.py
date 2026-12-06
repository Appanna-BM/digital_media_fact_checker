class ClaimCluster:
    """Represents a group of articles sharing a similar or recurring claim."""

    def __init__(
        self,
        cluster_id,
        representative_claim,
        articles=None,
        sources=None,
        similarity_scores=None,
        first_seen=None,
        last_seen=None,
        dominant_claim_count=None,
    ):
        self.cluster_id = cluster_id
        self.representative_claim = representative_claim or ""
        self.articles = articles if articles is not None else []
        self.sources = list(sources) if sources is not None else []
        self.similarity_scores = list(similarity_scores) if similarity_scores is not None else []
        self.first_seen = first_seen
        self.last_seen = last_seen
        self.dominant_claim_count = dominant_claim_count

        if self.articles and not self.sources:
            self.sources = sorted({a.get("source", "Unknown Source") for a in self.articles})
        self._update_time_bounds()

    def add_article(self, article, similarity_score=None):
        """Add an article dict (or ArticleNode) to this cluster and update metadata."""
        article_dict = article.to_dict() if hasattr(article, "to_dict") else dict(article)

        # Prevent duplicate URLs inside the same cluster
        existing_urls = {a.get("url") for a in self.articles if a.get("url")}
        if article_dict.get("url") and article_dict["url"] in existing_urls:
            return

        self.articles.append(article_dict)

        source = article_dict.get("source", "Unknown Source")
        if source and source not in self.sources:
            self.sources.append(source)

        if similarity_score is not None:
            self.similarity_scores.append(round(float(similarity_score), 4))

        self._update_time_bounds()

    def _update_time_bounds(self):
        timestamps = [
            a.get("normalized_time")
            for a in self.articles
            if a.get("normalized_time")
        ]
        if timestamps:
            sorted_times = sorted(timestamps)
            self.first_seen = sorted_times[0]
            self.last_seen = sorted_times[-1]

    def get_source_count(self):
        return len({a.get("source", "Unknown Source") for a in self.articles})

    def get_first_seen(self):
        return self.first_seen

    def get_last_seen(self):
        return self.last_seen

    def get_average_similarity(self):
        if not self.similarity_scores:
            return 0.0
        return round(sum(self.similarity_scores) / len(self.similarity_scores), 4)

    def to_dict(self):
        return {
            "cluster_id": self.cluster_id,
            "representative_claim": self.representative_claim,
            "article_count": len(self.articles),
            "source_count": self.get_source_count(),
            "sources": self.sources,
            "similarity_scores": self.similarity_scores,
            "average_similarity": self.get_average_similarity(),
            "first_seen": self.first_seen,
            "last_seen": self.last_seen,
            "dominant_claim_count": self.dominant_claim_count,
            "articles": [
                {
                    "title": a.get("title", "Untitled"),
                    "url": a.get("url", ""),
                    "source": a.get("source", "Unknown Source"),
                    "domain": a.get("domain", "unknown"),
                    "published_time": a.get("published_time", ""),
                    "normalized_time": a.get("normalized_time"),
                    "claims": a.get("claims", []),
                    "quotes": a.get("quotes", []),
                    "candidate_claims": a.get("candidate_claims", []),
                }
                for a in self.articles
            ],
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            cluster_id=data.get("cluster_id", "C000"),
            representative_claim=data.get("representative_claim", ""),
            articles=data.get("articles", []),
            sources=data.get("sources", []),
            similarity_scores=data.get("similarity_scores", []),
            first_seen=data.get("first_seen"),
            last_seen=data.get("last_seen"),
            dominant_claim_count=data.get("dominant_claim_count"),
        )
