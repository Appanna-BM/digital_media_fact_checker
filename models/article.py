from urllib.parse import urlparse


class ArticleNode:
    """Represents a single crawled news article and its extracted claim signals."""

    def __init__(
        self,
        title,
        url,
        source,
        published_time,
        content="",
        quotes=None,
        claims=None,
        dates=None,
        relative_times=None,
        candidate_claims=None,
        normalized_time=None,
        crawled_at=None,
    ):
        self.title = title or "Untitled"
        self.url = url or ""
        self.source = source or "Unknown Source"
        self.published_time = published_time or ""
        self.content = content or ""
        self.quotes = quotes or []
        self.claims = claims or []
        self.dates = dates or []
        self.relative_times = relative_times or []
        self.candidate_claims = candidate_claims or []
        self.normalized_time = normalized_time
        self.crawled_at = crawled_at
        self.domain = self._extract_domain(self.url)

    @staticmethod
    def _extract_domain(url):
        if not url:
            return "unknown"
        try:
            netloc = urlparse(url).netloc.lower()
            if netloc.startswith("www."):
                netloc = netloc[4:]
            return netloc or "unknown"
        except Exception:
            return "unknown"

    def to_dict(self):
        return {
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "domain": self.domain,
            "published_time": self.published_time,
            "normalized_time": self.normalized_time,
            "crawled_at": self.crawled_at,
            "content": self.content,
            "quotes": self.quotes,
            "claims": self.claims,
            "dates": self.dates,
            "relative_times": self.relative_times,
            "candidate_claims": self.candidate_claims,
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Article data must be a dictionary.")
        return cls(
            title=data.get("title", "Untitled"),
            url=data.get("url", ""),
            source=data.get("source", "Unknown Source"),
            published_time=data.get("published_time", ""),
            content=data.get("content", ""),
            quotes=data.get("quotes", []),
            claims=data.get("claims", []),
            dates=data.get("dates", []),
            relative_times=data.get("relative_times", []),
            candidate_claims=data.get("candidate_claims", []),
            normalized_time=data.get("normalized_time"),
            crawled_at=data.get("crawled_at"),
        )
