"""Skill tagging and HTML clean-up used by the silver layer (pure functions)."""
from pipeline.silver import _extract_skills, _strip_html


def test_extract_skills_finds_keywords_in_description_case_insensitively():
    skills = _extract_skills("We use Python and SQL daily, plus Kafka.", [])
    assert {"python", "sql", "kafka"} <= set(skills)


def test_extract_skills_reads_tags_too():
    assert _extract_skills(None, ["Airflow", "dbt"]) == ["airflow", "dbt"]


def test_extract_skills_uses_word_boundaries():
    # "r" is a tracked skill; it must not match inside other words
    skills = _extract_skills("Experience with Rust and restructuring teams", [])
    assert "rust" in skills
    assert "r" not in skills


def test_extract_skills_handles_missing_inputs():
    assert _extract_skills(None, None) == []
    assert _extract_skills("", "not-a-list") == []


def test_extract_skills_result_is_sorted_and_unique():
    skills = _extract_skills("python python PYTHON sql", [])
    assert skills == sorted(set(skills))


def test_strip_html_returns_plain_text():
    assert _strip_html("<p>Hello <b>world</b></p>") == "Hello world"


def test_strip_html_handles_empty_input():
    assert _strip_html(None) == ""
    assert _strip_html("") == ""
