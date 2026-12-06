import re
from datetime import datetime


class ClaimRegexExtractor:

    # ---------------------------------------
    # Extract direct quotations
    # ---------------------------------------

    def extract_quotes(self, text):

        patterns = [
            r'"([^"]{20,300})"',
            r'“([^”]{20,300})”',
            r"'([^']{20,300})'"
        ]

        quotes = []

        for pattern in patterns:

            matches = re.findall(
                pattern,
                text
            )

            for match in matches:

                quote = match.strip()

                if quote not in quotes:
                    quotes.append(quote)

        return quotes


    # ---------------------------------------
    # Extract statistical assertions
    # ---------------------------------------

    def extract_statistics(self, text):

        patterns = [

            # Percentages
            r'\b\d+(?:\.\d+)?\s*%\b',

            # Numbers + million/billion/thousand
            r'\b\d+(?:\.\d+)?\s*'
            r'(?:million|billion|thousand)\b',

            # Number + people/users/etc.
            r'\b\d+(?:\.\d+)?\s*'
            r'(?:people|users|students|cases|deaths|'
            r'patients|workers|employees)\b',

            # Currency
            r'(?:₹|\$|€|£)\s?'
            r'\d+(?:,\d{3})*(?:\.\d+)?'
        ]

        results = []

        for pattern in patterns:

            matches = re.findall(
                pattern,
                text,
                re.IGNORECASE
            )

            for match in matches:

                value = match.strip()

                if value not in results:
                    results.append(value)

        return results


    # ---------------------------------------
    # Extract dates
    # ---------------------------------------

    def extract_dates(self, text):

        patterns = [

            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',

            r'\b\d{4}-\d{2}-\d{2}\b',

            r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)'
            r'[a-z]*\s+\d{1,2},?\s+\d{4}\b'
        ]

        dates = []

        for pattern in patterns:

            matches = re.findall(
                pattern,
                text,
                re.IGNORECASE
            )

            for match in matches:

                if match not in dates:
                    dates.append(match)

        return dates


    # ---------------------------------------
    # Extract relative time expressions
    # ---------------------------------------

    def extract_relative_times(self, text):

        pattern = (
            r'\b\d+\s+'
            r'(?:minutes?|hours?|days?|weeks?)'
            r'\s+ago\b'
        )

        return re.findall(
            pattern,
            text,
            re.IGNORECASE
        )


    # ---------------------------------------
    # Main extraction function
    # ---------------------------------------

    def extract(self, text):

        quotes = self.extract_quotes(text)

        statistics = self.extract_statistics(text)

        dates = self.extract_dates(text)

        relative_times = self.extract_relative_times(text)

        return {
            "quotes": quotes,
            "statistics": statistics,
            "dates": dates,
            "relative_times": relative_times
        }