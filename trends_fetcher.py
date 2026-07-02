"""Fetch USA job-related trends from Google Trends."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass

from pytrends.request import TrendReq

from config import COUNTRY, JOB_SEED_KEYWORDS


@dataclass
class JobTrend:
    keyword: str
    score: int
    source: str
    related_queries: list[str]


JOB_PATTERN = re.compile(
    r"\b(job|jobs|career|careers|hiring|salary|remote|work|employment|"
    r"interview|resume|workforce|layoff|recruit|nurse|engineer|developer|"
    r"truck|warehouse|amazon|indeed|linkedin)\b",
    re.IGNORECASE,
)


def _is_job_related(text: str) -> bool:
    return bool(JOB_PATTERN.search(text))


def _safe_request(pytrends: TrendReq, retries: int = 3) -> None:
    for attempt in range(retries):
        try:
            return
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)


def fetch_trending_searches(country: str = COUNTRY) -> list[str]:
    pytrends = TrendReq(hl="en-US", tz=360)
    try:
        df = pytrends.trending_searches(pn=country.lower())
        if df is not None and not df.empty:
            return [str(x).strip() for x in df[0].tolist()[:25]]
    except Exception:
        pass
    return []


def fetch_realtime_trends(country: str = COUNTRY) -> list[dict]:
    pytrends = TrendReq(hl="en-US", tz=360)
    try:
        data = pytrends.realtime_trending_searches(pn=country)
        if data is not None and not data.empty:
            results = []
            for _, row in data.head(20).iterrows():
                title = str(row.get("title", "")).strip()
                if title:
                    results.append(
                        {
                            "title": title,
                            "entity_names": str(row.get("entityNames", "")),
                        }
                    )
            return results
    except Exception:
        pass
    return []


def fetch_rising_job_keywords(seed_keywords: list[str] | None = None) -> list[JobTrend]:
    seeds = seed_keywords or JOB_SEED_KEYWORDS
    pytrends = TrendReq(hl="en-US", tz=360)
    trends: dict[str, JobTrend] = {}

    for seed in seeds:
        try:
            pytrends.build_payload([seed], timeframe="now 7-d", geo=COUNTRY)
            related = pytrends.related_queries()
            if not related or seed not in related:
                continue

            rising_df = related[seed].get("rising")
            top_df = related[seed].get("top")

            related_list: list[str] = []
            if rising_df is not None and not rising_df.empty:
                for _, row in rising_df.head(8).iterrows():
                    query = str(row["query"]).strip()
                    value = row.get("value", 0)
                    score = int(value) if str(value).isdigit() else 100
                    if _is_job_related(query):
                        related_list.append(query)
                        existing = trends.get(query.lower())
                        if not existing or score > existing.score:
                            trends[query.lower()] = JobTrend(
                                keyword=query,
                                score=score,
                                source=f"rising from '{seed}'",
                                related_queries=[],
                            )

            if top_df is not None and not top_df.empty:
                for _, row in top_df.head(5).iterrows():
                    query = str(row["query"]).strip()
                    if _is_job_related(query) and query.lower() not in trends:
                        trends[query.lower()] = JobTrend(
                            keyword=query,
                            score=50,
                            source=f"top from '{seed}'",
                            related_queries=[],
                        )

            for trend in trends.values():
                if seed in trend.related_queries:
                    continue
                trend.related_queries.append(seed)

            time.sleep(1)
        except Exception:
            continue

    return sorted(trends.values(), key=lambda t: t.score, reverse=True)


def pick_best_job_trend() -> JobTrend:
    """Pick the best USA job trend for a short video."""
    candidates: list[JobTrend] = []

    rising = fetch_rising_job_keywords()
    candidates.extend(rising[:5])

    for item in fetch_realtime_trends():
        title = item["title"]
        if _is_job_related(title):
            candidates.append(
                JobTrend(
                    keyword=title,
                    score=200,
                    source="realtime trending",
                    related_queries=[],
                )
            )

    for term in fetch_trending_searches():
        if _is_job_related(term):
            candidates.append(
                JobTrend(
                    keyword=term,
                    score=150,
                    source="daily trending",
                    related_queries=[],
                )
            )

    if not candidates:
        return JobTrend(
            keyword="Remote Jobs in USA 2026",
            score=100,
            source="fallback",
            related_queries=["work from home", "usa jobs"],
        )

    seen: set[str] = set()
    unique: list[JobTrend] = []
    for item in sorted(candidates, key=lambda t: t.score, reverse=True):
        key = item.keyword.lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)

    return unique[0]
