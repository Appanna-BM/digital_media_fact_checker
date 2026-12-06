class ArticleNode:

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
        relative_times=None
    ):

        self.title = title

        self.url = url

        self.source = source

        self.published_time = published_time

        self.content = content

        self.quotes = quotes or []

        self.claims = claims or []

        self.dates = dates or []

        self.relative_times = relative_times or []


    def to_dict(self):

        return {

            "title": self.title,

            "url": self.url,

            "source": self.source,

            "published_time": self.published_time,

            "content": self.content,

            "quotes": self.quotes,

            "claims": self.claims,

            "dates": self.dates,

            "relative_times": self.relative_times
        }