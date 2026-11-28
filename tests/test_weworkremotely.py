"""We Work Remotely parser, run against a small saved HTML snippet (no network).

The snippet documents the markup the scraper expects. If the live site changes
its structure, the scraper returns 0 jobs and logs a warning; update the
selectors in pipeline/extractors/weworkremotely.py and this fixture together.
"""
import logging

from pipeline.extractors import weworkremotely

SAMPLE_HTML = """
<html><body>
<section class="jobs">
  <h2>Programming</h2>
  <ul>
    <li class="view-all"><a href="/categories/programming">View all</a></li>
    <li>
      <a href="/remote-jobs/acme-data-engineer">
        <span class="company">Acme</span>
        <span class="title">Data Engineer</span>
        <span class="region">Worldwide</span>
      </a>
    </li>
    <li><a href="/remote-jobs/no-title"><span class="company">Ghost</span></a></li>
  </ul>
</section>
</body></html>
"""


class FakeResponse:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        pass


def test_extract_parses_job_rows_and_skips_headers_and_untitled_rows(monkeypatch):
    monkeypatch.setattr(weworkremotely.requests, "get", lambda *a, **k: FakeResponse(SAMPLE_HTML))
    jobs = weworkremotely.extract()

    assert len(jobs) == 1
    job = jobs[0]
    assert job["title"] == "Data Engineer"
    assert job["company"] == "Acme"
    assert job["category"] == "Programming"
    assert job["location"] == "Worldwide"
    assert job["url"].endswith("/remote-jobs/acme-data-engineer")


def test_extract_warns_loudly_when_page_yields_no_jobs(monkeypatch, caplog):
    monkeypatch.setattr(weworkremotely.requests, "get", lambda *a, **k: FakeResponse("<html></html>"))
    with caplog.at_level(logging.WARNING):
        jobs = weworkremotely.extract()

    assert jobs == []
    assert "markup may have changed" in caplog.text
