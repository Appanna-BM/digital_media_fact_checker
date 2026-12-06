import feedparser
import requests

from bs4 import BeautifulSoup

from models.article import ArticleNode
from extractor.claim_regex import ClaimRegexExtractor


class RSSAndArchiveScraper:

    def __init__(self):

        self.extractor = ClaimRegexExtractor()

        self.headers = {
            "User-Agent":
                "Mozilla/5.0 "
                "(Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 "
                "Chrome/120.0 Safari/537.36"
        }


    def fetch_article_text(self, url):

        try:

            response = requests.get(
                url,
                headers=self.headers,
                timeout=10
            )

            response.raise_for_status()

            soup = BeautifulSoup(
                response.text,
                "html.parser"
            )

            paragraphs = soup.find_all("p")

            text = " ".join(
                p.get_text(" ", strip=True)
                for p in paragraphs
            )

            return text

        except Exception as e:

            print("Article fetch error:", e)

            return ""


    def crawl_feed(self, feed_url, limit=10):

        print("\nCrawling:", feed_url)

        feed = feedparser.parse(feed_url)

        articles = []

        for entry in feed.entries[:limit]:

            title = entry.get(
                "title",
                "Untitled"
            )

            url = entry.get(
                "link",
                ""
            )

            published = entry.get(
                "published",
                entry.get("updated", "")
            )

            source = feed.feed.get(
                "title",
                "Unknown Source"
            )

            content = self.fetch_article_text(url)

            extracted = self.extractor.extract(
                content
            )

            article = ArticleNode(

                title=title,

                url=url,

                source=source,

                published_time=published,

                content=content,

                quotes=extracted["quotes"],

                claims=extracted["statistics"]
            )

            articles.append(article)

        return articles