import re


class ClaimRegexExtractor:
    """Extracts quotations, statistical assertions, dates, relative times, and candidate claims using regex."""

    CLAIM_VERB_PATTERN = re.compile(
        r"\b(?:announced|announces|announce|claimed|claims|claim|reported|reports|report|"
        r"said|says|confirmed|confirms|confirm|found|finds|revealed|reveals|"
        r"increased|decreased|rose|fell|dropped|surged|warned|estimated|projected)\b",
        re.IGNORECASE,
    )

    @staticmethod
    def _safe_text(text):
        if not text or not isinstance(text, str):
            return ""
        return text

    def extract_quotes(self, text):
        text = self._safe_text(text)
        if not text:
            return []

        patterns = [
            r'"([^"]{15,300})"',
            r'“([^”]{15,300})”',
            r"(?:^|\s)'([^']{15,300})'(?=\s|[.,;!?]|$)",
        ]

        quotes = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                quote = re.sub(r"\s+", " ", match).strip()
                if quote and quote not in quotes:
                    quotes.append(quote)
        return quotes

    def extract_statistics(self, text):
        text = self._safe_text(text)
        if not text:
            return []

        patterns = [
            # Currency with optional scale word (e.g. ₹50 million, $1.2 billion)
            r"(?:₹|\$|€|£)\s?\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:million|billion|thousand|crore|lakh))?",
            # Percentages (e.g. 20%, 37.5%)
            r"\b\d+(?:,\d{3})*(?:\.\d+)?\s*%",
            # Numbers + scale word (e.g. 10 million)
            r"\b\d+(?:,\d{3})*(?:\.\d+)?\s+(?:million|billion|thousand|crore|lakh)\b",
            # Number + count unit (e.g. 5000 people)
            r"\b\d+(?:,\d{3})*(?:\.\d+)?\s+(?:people|users|students|cases|deaths|patients|workers|employees|voters|households|jobs)\b",
        ]

        results = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                value = re.sub(r"\s+", " ", match).strip()
                if value and value not in results:
                    results.append(value)
        return results

    def extract_dates(self, text):
        text = self._safe_text(text)
        if not text:
            return []

        patterns = [
            r"\b\d{4}-\d{2}-\d{2}\b",
            r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
            r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
            r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
            r"\s+\d{1,2},?\s+\d{4}\b",
            r"\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
            r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
            r",?\s+\d{4}\b",
        ]

        dates = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                value = re.sub(r"\s+", " ", match).strip()
                if value and value not in dates:
                    dates.append(value)
        return dates

    def extract_relative_times(self, text):
        text = self._safe_text(text)
        if not text:
            return []

        pattern = r"\b\d+\s+(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)\s+ago\b"
        matches = re.findall(pattern, text, re.IGNORECASE)

        results = []
        for match in matches:
            value = re.sub(r"\s+", " ", match).strip()
            if value and value not in results:
                results.append(value)
        return results

    def extract_candidate_claims(self, text, title=""):
        """
        Extract sentence-level candidate claims containing statistics, quotes, or reporting verbs.
        Falls back to the title if no body sentence matches.
        """
        text = self._safe_text(text)
        title = self._safe_text(title).strip()

        candidates = []
        if text:
            sentences = re.split(r"(?<=[.!?])\s+", text)
            for sentence in sentences:
                clean = re.sub(r"\s+", " ", sentence).strip()
                if len(clean) < 25 or len(clean) > 350:
                    continue
                has_stat = bool(self.extract_statistics(clean))
                has_quote = bool(self.extract_quotes(clean))
                has_verb = bool(self.CLAIM_VERB_PATTERN.search(clean))
                if has_stat or has_quote or has_verb:
                    if clean not in candidates:
                        candidates.append(clean)
                if len(candidates) >= 8:
                    break

        if title and title not in candidates:
            candidates.insert(0, title)

        return candidates

    def extract(self, text, title=""):
        text = self._safe_text(text)
        quotes = self.extract_quotes(text)
        statistics = self.extract_statistics(text)
        dates = self.extract_dates(text)
        relative_times = self.extract_relative_times(text)
        candidate_claims = self.extract_candidate_claims(text, title=title)

        return {
            "quotes": quotes,
            "statistics": statistics,
            "dates": dates,
            "relative_times": relative_times,
            "candidate_claims": candidate_claims,
        }
