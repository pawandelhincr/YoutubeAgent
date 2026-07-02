"""Generate YouTube Shorts script from a job trend."""

from __future__ import annotations

from dataclasses import dataclass

from trends_fetcher import JobTrend


@dataclass
class VideoScript:
    title: str
    description: str
    tags: list[str]
    hook: str
    slides: list[str]
    cta: str
    full_narration: str


def _clean_keyword(keyword: str) -> str:
    return keyword.strip().title()


def generate_script(trend: JobTrend) -> VideoScript:
    keyword = _clean_keyword(trend.keyword)
    title = f"{keyword} Is Trending in USA Right Now #Shorts"

    hook = f"Breaking: {keyword} is exploding across the USA job market right now."

    slides = [
        f"Trend Alert: {keyword}",
        "Why Americans are searching this today",
        "High demand + growing hiring activity",
        "Skills and roles getting the most attention",
        "Apply early before competition spikes",
    ]

    if trend.related_queries:
        related = ", ".join(trend.related_queries[:2])
        slides.insert(3, f"Related searches: {related}")

    cta = "Follow for daily USA job trends and career tips."

    narration_parts = [hook, *slides[:-1], slides[-1], cta]
    full_narration = " ".join(narration_parts)

    description = f"""🔥 {keyword} is trending in the USA job market!

In this short we cover:
• Why this trend is rising now
• What it means for job seekers
• How to position yourself fast

📈 Source: Google Trends ({trend.source})

#Shorts #USAJobs #Career #JobSearch #Trending #Hiring #WorkFromHome
"""

    tags = [
        keyword.lower(),
        "usa jobs",
        "job trends",
        "career tips",
        "hiring usa",
        "shorts",
        "youtube shorts",
        "work in usa",
        "job search 2026",
    ]

    return VideoScript(
        title=title[:100],
        description=description.strip(),
        tags=tags,
        hook=hook,
        slides=slides,
        cta=cta,
        full_narration=full_narration,
    )
