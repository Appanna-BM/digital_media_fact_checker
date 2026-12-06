import json
import os


class DiffusionFileStore:

    def __init__(self, file_path):

        self.file_path = file_path

        directory = os.path.dirname(file_path)

        if directory:
            os.makedirs(directory, exist_ok=True)


    def save_article(self, article):

        with open(
            self.file_path,
            "a",
            encoding="utf-8"
        ) as file:

            json.dump(
                article.to_dict(),
                file,
                ensure_ascii=False
            )

            file.write("\n")


    def load_articles(self):

        if not os.path.exists(self.file_path):
            return []

        articles = []

        with open(
            self.file_path,
            "r",
            encoding="utf-8"
        ) as file:

            for line in file:

                line = line.strip()

                if line:

                    try:
                        articles.append(json.loads(line))

                    except json.JSONDecodeError:
                        continue

        return articles