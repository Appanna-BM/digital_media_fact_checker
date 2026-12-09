from datetime import datetime, timezone
from urllib.parse import urlparse

import feedparser
import requests
from bs4 import BeautifulSoup

from extractor.claim_regex import ClaimRegexExtractor
from models.article import ArticleNode


class RSSAndArchiveScraper:
    """Crawls RSS feeds, fetches article HTML, and extracts claim elements."""

    def __init__(self, timeout=12):
        self.extractor = ClaimRegexExtractor()
        self.timeout = timeout
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        }

    @staticmethod
    def _validate_url(url):
        if not url or not isinstance(url, str):
            raise ValueError("Please provide a valid RSS feed URL.")
        parsed = urlparse(url.strip())
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("RSS feed URL must start with http:// or https:// and include a valid domain.")
        return url.strip()

    @staticmethod
    def _clean_html_text(html_fragment):
        if not html_fragment:
            return ""
        soup = BeautifulSoup(html_fragment, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        return " ".join(soup.get_text(" ", strip=True).split())

    def fetch_article_text(self, url):
        if not url:
            return ""
        try:
            response = requests.get(
                url,
                headers=self.headers,
                timeout=self.timeout,
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            for tag in soup(["script", "style", "noscript", "aside", "nav", "footer"]):
                tag.decompose()

            # Prefer main/article body to avoid related-story promo cards
            container = soup.find("article") or soup.find("main") or soup
            paragraphs = container.find_all("p")
            if not paragraphs:
                paragraphs = soup.find_all("p")
            text = " ".join(
                p.get_text(" ", strip=True)
                for p in paragraphs
                if p.get_text(strip=True)
            )
            return " ".join(text.split())
        except Exception:
            return ""

    def crawl_feed(self, feed_url, limit=10):
        feed_url = self._validate_url(feed_url)

        try:
            limit = max(1, min(int(limit), 50))
        except (TypeError, ValueError):
            limit = 10

        try:
            response = requests.get(feed_url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            feed = feedparser.parse(response.content)
        except requests.RequestException as exc:
            raise RuntimeError(f"Could not reach RSS feed: {exc}") from exc

        if not getattr(feed, "entries", None):
            if getattr(feed, "bozo", False):
                raise RuntimeError("The provided URL did not return a valid RSS or Atom feed.")
            raise RuntimeError("The RSS feed returned zero entries.")

        feed_title = (
            feed.feed.get("title")
            or urlparse(feed_url).netloc
            or "Unknown Source"
        )

        articles = []
        crawled_at = datetime.now(timezone.utc).isoformat()

        for entry in feed.entries[:limit]:
            title = (entry.get("title") or "Untitled").strip()
            url = (entry.get("link") or "").strip()
            published = (
                entry.get("published")
                or entry.get("updated")
                or entry.get("pubDate")
                or ""
            )

            entry_source = feed_title
            if isinstance(entry.get("source"), dict) and entry["source"].get("title"):
                entry_source = entry["source"]["title"]

            content = self.fetch_article_text(url)
            if not content:
                # Fall back to RSS summary/description when full page scraping is blocked or empty
                summary_html = entry.get("summary") or entry.get("description") or ""
                content = self._clean_html_text(summary_html)

            extraction_input = f"{title}. {content}".strip() if content else title
            extracted = self.extractor.extract(extraction_input, title=title)

            article = ArticleNode(
                title=title,
                url=url,
                source=entry_source,
                published_time=published,
                content=content,
                quotes=extracted["quotes"],
                claims=extracted["statistics"],
                dates=extracted["dates"],
                relative_times=extracted["relative_times"],
                candidate_claims=extracted["candidate_claims"],
                crawled_at=crawled_at,
            )
            articles.append(article)

        return articles
