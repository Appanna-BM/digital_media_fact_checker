from email.utils import parsedate_to_datetime
import re

import pandas as pd


class SourceTracer:
    """Normalizes publication timestamps to UTC and traces potential patient-zero propagation chains."""

    RELATIVE_PATTERN = re.compile(
        r"(?P<amount>\d+)\s+(?P<unit>seconds?|minutes?|hours?|days?|weeks?)\s+ago",
        re.IGNORECASE,
    )

    @classmethod
    def format_delta(cls, seconds):
        if seconds is None or pd.isna(seconds):
            return "Unknown delay"
        seconds = max(0, int(round(seconds)))
        if seconds < 60:
            return f"+{seconds} sec"
        minutes = seconds // 60
        if minutes < 60:
            return f"+{minutes} min"
        hours = minutes // 60
        rem_minutes = minutes % 60
        if hours < 24:
            return f"+{hours}h {rem_minutes}m" if rem_minutes else f"+{hours}h"
        days = hours // 24
        rem_hours = hours % 24
        return f"+{days}d {rem_hours}h" if rem_hours else f"+{days}d"

    @classmethod
    def normalize_timestamp(cls, raw_time, relative_times=None, reference_time=None):
        """
        Normalize ISO, RSS (RFC 2822), common datetime formats, or relative timestamps to UTC ISO string.
        Returns None if timestamp cannot be parsed.
        """
        if raw_time and isinstance(raw_time, str):
            text = raw_time.strip()
            if text:
                # Try RFC 2822 RSS timestamp first
                try:
                    dt = parsedate_to_datetime(text)
                    ts = pd.Timestamp(dt)
                    if ts.tzinfo is None:
                        ts = ts.tz_localize("UTC")
                    else:
                        ts = ts.tz_convert("UTC")
                    return ts.isoformat()
                except Exception:
                    pass

                # Try Pandas general parser for ISO / common formats
                ts = pd.to_datetime(text, utc=True, errors="coerce")
                if not pd.isna(ts):
                    return ts.isoformat()

        # Fallback: relative timestamp (e.g. "2 hours ago") anchored to crawled_at
        if relative_times and reference_time:
            ref_ts = pd.to_datetime(reference_time, utc=True, errors="coerce")
            if not pd.isna(ref_ts):
                for rel in relative_times:
                    match = cls.RELATIVE_PATTERN.search(str(rel))
                    if match:
                        amount = int(match.group("amount"))
                        unit = match.group("unit").lower().rstrip("s") + "s"
                        delta = pd.Timedelta(**{unit: amount})
                        return (ref_ts - delta).isoformat()

        return None

    def normalize_articles(self, articles):
        """
        Return copies of article dicts enriched with `normalized_time` (UTC ISO)
        and normalization statistics.
        """
        enriched = []
        normalized_count = 0

        for article in articles:
            item = article.to_dict() if hasattr(article, "to_dict") else dict(article)
            norm = item.get("normalized_time")
            if not norm:
                norm = self.normalize_timestamp(
                    item.get("published_time"),
                    relative_times=item.get("relative_times"),
                    reference_time=item.get("crawled_at"),
                )
            else:
                # Re-validate cached normalized_time
                ts = pd.to_datetime(norm, utc=True, errors="coerce")
                norm = ts.isoformat() if not pd.isna(ts) else None

            item["normalized_time"] = norm
            if norm:
                normalized_count += 1
            enriched.append(item)

        total = len(enriched)
        rate = round((normalized_count / total) * 100.0, 2) if total > 0 else 0.0
        return enriched, {
            "normalized_count": normalized_count,
            "total_count": total,
            "normalization_rate": rate,
        }

    def trace_cluster(self, cluster):
        """
        Sort cluster articles by UTC timestamp using Pandas, identify the earliest
        observed article as the Potential Patient-Zero Source, and compute step delays.
        """
        cluster_dict = cluster.to_dict() if hasattr(cluster, "to_dict") else dict(cluster)
        articles = cluster_dict.get("articles", [])
        if not articles:
            return None

        rows = []
        for art in articles:
            norm_time = art.get("normalized_time") or self.normalize_timestamp(
                art.get("published_time"),
                relative_times=art.get("relative_times"),
                reference_time=art.get("crawled_at"),
            )
            parsed_ts = pd.to_datetime(norm_time, utc=True, errors="coerce")
            rows.append(
                {
                    "title": art.get("title", "Untitled"),
                    "url": art.get("url", ""),
                    "source": art.get("source", "Unknown Source"),
                    "domain": art.get("domain", "unknown"),
                    "published_time": art.get("published_time", ""),
                    "normalized_time": norm_time,
                    "ts": parsed_ts,
                }
            )

        df = pd.DataFrame(rows)
        # Sort timestamped rows chronologically; place unparseable timestamps last
        df = df.sort_values(by="ts", ascending=True, na_position="last").reset_index(drop=True)

        # Compute Pandas time deltas between consecutive publications and from patient-zero
        df["step_delta_sec"] = df["ts"].diff().dt.total_seconds()
        origin_ts = df.loc[0, "ts"]
        if not pd.isna(origin_ts):
            df["from_origin_sec"] = (df["ts"] - origin_ts).dt.total_seconds()
        else:
            df["from_origin_sec"] = float("nan")

        chain = []
        for idx, row in df.iterrows():
            ts_val = row["ts"]
            display_time = (
                ts_val.strftime("%Y-%m-%d %H:%M UTC")
                if not pd.isna(ts_val)
                else (row["published_time"] or "Timestamp unavailable")
            )
            step_sec = None if pd.isna(row["step_delta_sec"]) else float(row["step_delta_sec"])
            origin_sec = None if pd.isna(row["from_origin_sec"]) else float(row["from_origin_sec"])

            chain.append(
                {
                    "step": int(idx) + 1,
                    "is_potential_patient_zero": idx == 0,
                    "title": row["title"],
                    "url": row["url"],
                    "source": row["source"],
                    "domain": row["domain"],
                    "published_time": row["published_time"],
                    "normalized_time": row["normalized_time"],
                    "display_time": display_time,
                    "delay_since_previous_sec": step_sec,
                    "delay_since_previous_label": (
                        "Earliest Observed" if idx == 0 else self.format_delta(step_sec)
                    ),
                    "delay_from_origin_sec": origin_sec,
                    "delay_from_origin_label": (
                        "Potential Patient-Zero" if idx == 0 else self.format_delta(origin_sec)
                    ),
                }
            )

        origin_source = chain[0]["source"]
        origin_domain = chain[0]["domain"]
        origin_url = chain[0]["url"]

        secondary_sources = sorted(
            {
                hop["source"]
                for hop in chain[1:]
                if hop["source"] and hop["source"] != origin_source
            }
        )
        secondary_domains = sorted(
            {
                hop["domain"]
                for hop in chain[1:]
                if hop["domain"] and hop["domain"] != origin_domain
            }
        )

        # Fallback to article-level secondary count if same feed/source republished multiple URLs
        secondary_article_count = max(len(chain) - 1, 0)

        return {
            "cluster_id": cluster_dict.get("cluster_id"),
            "claim": cluster_dict.get("representative_claim", ""),
            "potential_patient_zero_source": origin_source,
            "potential_patient_zero_domain": origin_domain,
            "potential_patient_zero_url": origin_url,
            "first_seen": chain[0]["display_time"],
            "last_seen": chain[-1]["display_time"],
            "secondary_sources_count": len(secondary_sources) if secondary_sources else secondary_article_count,
            "secondary_domains_count": len(secondary_domains),
            "secondary_sources": secondary_sources,
            "chain": chain,
        }

    def trace_all(self, clusters):
        """Trace propagation chains across all claim clusters."""
        traces = []
        for cluster in clusters:
            traced = self.trace_cluster(cluster)
            if traced:
                traces.append(traced)
        return traces
