from flask import Flask, render_template, request, redirect, url_for, flash

app=Flask(__name__)

@app.route("/")
def dashboard():
    return render_template("dashboard.html")

@app.route("/crawler", methods=["GET", "POST"])
def crawler_page():

    if request.method == "POST":

        feed_url = request.form.get("feed_url")
        limit = request.form.get("limit", 10)

        try:
            limit = int(limit)
        except ValueError:
            limit = 10

        if not feed_url:
            flash(
                "Please enter an RSS feed URL.",
                "error"
            )
            return redirect(url_for("crawler_page"))

        try:

            articles = crawler.crawl_feed(
                feed_url,
                limit
            )

            for article in articles:
                store.save_article(article)

            flash(
                f"Successfully crawled {len(articles)} articles.",
                "success"
            )

        except Exception as e:

            flash(
                f"Crawling failed: {str(e)}",
                "error"
            )

        return redirect(url_for("crawler_page"))

    return render_template("crawler.html")

@app.route("/claims")
def claims():
    articles = store.load_articles()

    return render_template(
        "claims.html",
        claims=articles
    )

@app.route("/clusters")
def clusters():
    return "<h1>#</h1>"

@app.route("/propagation")
def propagation():
    return "<h1>#</h1>"

@app.route("/analytics")
def analytics():
    return "<h1>#</h1>"

if __name__=="__main__":
    app.run(debug=True)
