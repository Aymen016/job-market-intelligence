"""We Work Remotely extractor, using the official public RSS feeds.

WWR publishes RSS feeds (all jobs, or one per category) and asks that links are
attributed back to We Work Remotely. RSS is far more stable than scraping the
HTML listing page, whose markup changes without notice.

Feed items carry the title as "Company: Job title", plus region, category,
type, skills and an HTML description. Missing fields are tolerated.
"""
from __future__ import annotations

import logging
from typing import Any

import requests
from bs4 import BeautifulSoup

from pipeline.config import HEADERS, REQUEST_TIMEOUT, WWR_FEED_URLS

logger = logging.getLogger(__name__)


def _text(item, name: str) -> str:
    el = item.find(name)
    return el.get_text(strip=True) if el else ""


def _parse_item(item) -> dict[str, Any] | None:
    raw_title = _text(item, "title")
    company, sep, title = raw_title.partition(": ")
    if not sep:  # no "Company: " prefix
        company, title = "", raw_title

    url = _text(item, "link") or _text(item, "guid")
    if not title or not url:
        return None  # malformed item, skip

    skills = _text(item, "skills")
    return {
        "title":       title,
        "company":     company,
        "location":    _text(item, "region") or "Worldwide",
        "category":    _text(item, "category") or "Other",
        "url":         url,
        "tags":        [t.strip() for t in skills.split(",") if t.strip()],
        "description": _text(item, "description"),
        "salary":      "",
    }


def extract() -> list[dict[str, Any]]:
    """Fetch job listings from the configured We Work Remotely RSS feeds."""
    jobs: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for feed_url in WWR_FEED_URLS:
        logger.info("WeWorkRemotely: fetching %s", feed_url)
        response = requests.get(feed_url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()  # let the flow's retry logic handle failures

        soup = BeautifulSoup(response.content, "xml")
        for item in soup.find_all("item"):
            job = _parse_item(item)
            if job and job["url"] not in seen_urls:
                seen_urls.add(job["url"])
                jobs.append(job)

    if not jobs:
        logger.warning(
            "WeWorkRemotely: parsed 0 jobs from %d feed(s); the feed format "
            "may have changed, so check the item field names",
            len(WWR_FEED_URLS),
        )
    logger.info("WeWorkRemotely: collected %d records", len(jobs))
    return jobs
