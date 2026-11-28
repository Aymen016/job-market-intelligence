"""We Work Remotely RSS parser, run against a small saved feed (no network).

The sample documents the feed fields the extractor expects. If the live feed
changes shape, the extractor returns 0 jobs and logs a warning; update
pipeline/extractors/weworkremotely.py and this fixture together.
"""
import logging

from pipeline.extractors import weworkremotely

SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <title>We Work Remotely: Programming Jobs</title>
  <item>
    <title>Acme: Senior Data Engineer</title>
    <region>Anywhere in the World</region>
    <category>Back-End Programming</category>
    <skills>Python, SQL, Airflow</skills>
    <description><![CDATA[<p>Build <b>pipelines</b> with Python.</p>]]></description>
    <link>https://weworkremotely.com/remote-jobs/acme-senior-data-engineer</link>
    <guid>https://weworkremotely.com/remote-jobs/acme-senior-data-engineer</guid>
  </item>
  <item>
    <title>Untitled role with no company prefix</title>
    <link>https://weworkremotely.com/remote-jobs/no-prefix</link>
  </item>
  <item>
    <title>Ghost: Missing link</title>
  </item>
</channel></rss>
"""


class FakeResponse:
    def __init__(self, xml: str):
        self.content = xml.encode("utf-8")

    def raise_for_status(self):
        pass


def patch_feeds(monkeypatch, xml: str, urls=("https://example.test/feed.rss",)):
    monkeypatch.setattr(weworkremotely, "WWR_FEED_URLS", list(urls))
    monkeypatch.setattr(weworkremotely.requests, "get", lambda *a, **k: FakeResponse(xml))


def test_extract_parses_items_and_splits_company_from_title(monkeypatch):
    patch_feeds(monkeypatch, SAMPLE_RSS)
    jobs = weworkremotely.extract()

    assert len(jobs) == 2  # the item without a link is skipped
    first = jobs[0]
    assert first["company"] == "Acme"
    assert first["title"] == "Senior Data Engineer"
    assert first["location"] == "Anywhere in the World"
    assert first["category"] == "Back-End Programming"
    assert first["tags"] == ["Python", "SQL", "Airflow"]
    assert "<b>pipelines</b>" in first["description"]  # raw HTML; silver strips it
    assert first["url"].endswith("/acme-senior-data-engineer")


def test_extract_handles_titles_without_company_prefix_and_missing_fields(monkeypatch):
    patch_feeds(monkeypatch, SAMPLE_RSS)
    second = weworkremotely.extract()[1]

    assert second["company"] == ""
    assert second["title"] == "Untitled role with no company prefix"
    assert second["location"] == "Worldwide"
    assert second["category"] == "Other"
    assert second["tags"] == []


def test_extract_dedupes_across_feeds(monkeypatch):
    patch_feeds(monkeypatch, SAMPLE_RSS, urls=("https://example.test/a.rss", "https://example.test/b.rss"))
    assert len(weworkremotely.extract()) == 2


def test_extract_warns_loudly_when_feed_yields_no_jobs(monkeypatch, caplog):
    patch_feeds(monkeypatch, "<rss><channel></channel></rss>")
    with caplog.at_level(logging.WARNING):
        jobs = weworkremotely.extract()

    assert jobs == []
    assert "feed format may have changed" in caplog.text
