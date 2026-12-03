"""Record validation: enums, dates, snake_case keys, stage, paths. The example in db/ must validate."""

import json
from pathlib import Path

import pytest
from tracker_fakes import ID, cv_version, lead, record

from ieakaso.tracker import STATUS_LIFECYCLE, STATUSES, InvalidRecordError, load, problems, validate

REPO = Path(__file__).resolve().parents[1]
EXAMPLE_MOTIVATION = (
    "I have run payment systems for years and want to build them for a company whose product is the payment itself."
)


def test_the_status_lifecycle_lists_every_status_once():
    assert sorted(STATUS_LIFECYCLE) == sorted(STATUSES)


def test_the_example_record_and_the_lead_record_are_valid():
    assert problems(record()) == []
    assert problems(lead()) == []


def test_the_example_in_db_validates():
    db = load(REPO / "db" / "ieakaso_db_example.json")

    assert db.error is None
    assert len(db.records) == 1
    assert db.records[0] == record(cv_version="cv_2026-10-12", personal_motivation=EXAMPLE_MOTIVATION)
    assert db.cv_versions == [
        cv_version(),
        cv_version(
            id="cv_2026-10-12",
            label="cv_for_acme",
            path="input/candidate/documents/cv/cv_2026-10-12/cv_for_acme.pdf",
            captured_at="2026-10-12",
            tailored_for=ID,
        ),
    ]


def test_the_example_is_the_one_in_the_database_doc():
    doc = (REPO / "docs" / "database.md").read_text()
    block = doc.split("```jsonc\n", 1)[1].split("```", 1)[0]

    assert json.loads(block) == json.loads((REPO / "db" / "ieakaso_db_example.json").read_text())


def broken(**overrides) -> dict:
    return record(**overrides)


@pytest.mark.parametrize(
    "bad",
    [
        broken(status="ghosted"),
        broken(created_at="2026-13-01"),
        broken(created_at="10/10/2026"),
        broken(applied_on="2026-1-2"),
        broken(stage=3),  # only 2 stages
        broken(stage=-1),
        broken(stage=True),
        broken(stage="1"),
        broken(company=""),
        broken(company=5),
        broken(analysis={"on": "2026-10-10", "doc": "a.md", "score": 101, "verdict": "Apply"}),
        broken(analysis={"on": "2026-10-10", "doc": "a.md", "score": 80, "verdict": "Maybe"}),
        broken(analysis={"on": "2026-10-10", "doc": "a.md", "score": 80}),
        broken(cover_letter="/abs/path.md"),
        broken(cover_letter="../outside.md"),
        broken(cover_letter="a\\b.md"),
        broken(company_research="/abs/path.md"),
        broken(company_research="../outside.md"),
        broken(company_research=5),
        broken(evidence_bank="/abs/path.md"),
        broken(evidence_bank="../outside.md"),
        broken(evidence_bank=5),
        broken(preps=None),
        broken(preps=[f"{ID}_screening-prep.md"]),
        broken(preps=[{"stage": "recruiter-screening"}]),
        broken(preps=[{"stage": "recruiter-screening", "path": "/abs/path.md"}]),
        broken(preps=[{"stage": "recruiter-screening", "path": "../outside.md"}]),
        broken(preps=[{"stage": "Recruiter Screening", "path": "a.md"}]),
        broken(preps=[{"stage": "", "path": "a.md"}]),
        broken(preps=[{"stage": "hiring-manager", "path": "a.md"}, {"stage": "hiring-manager", "path": "b.md"}]),
        broken(mock_interviews=None),
        broken(mock_interviews="a.md"),
        broken(mock_interviews=["/abs/path.md"]),
        broken(mock_interviews=["../outside.md"]),
        broken(mock_interviews=["a.md", "a.md"]),
        broken(salary_expectation={"period": "weekly", "min": 1, "max": 2, "currency": "EUR"}),
        broken(salary_expectation={"period": "yearly", "min": 3, "max": 2, "currency": "EUR"}),
        broken(salary_expectation={"period": "yearly", "min": 1, "max": 2, "currency": "euro"}),
        broken(location={"city": "Berlin", "country": "Germany"}),
        broken(location={"city": "Berlin"}),
        broken(contacts=[{"contact_type": "boss", "name": "J", "linkedin_url": None, "email": None}]),
        broken(contacts=[{"contact_type": "recruiter", "name": "", "linkedin_url": None, "email": None}]),
        broken(stages=[{"name": "", "description": ""}]),
        broken(status_history=[{"status": "lead", "on": "yesterday"}]),
        broken(status_history=[]),
        broken(notes=None),
        broken(surprise="x"),
        broken(source={"board": None, "board_url": None, "form_url": None}),
    ],
)
def test_invalid_records_are_reported(bad: dict):
    assert problems(bad)
    with pytest.raises(InvalidRecordError):
        validate(bad)


def test_keys_must_be_snake_case():
    bad = record()
    bad["source"]["formUrl"] = "x"

    assert any("formUrl" in p for p in problems(bad))


def test_a_missing_key_is_reported():
    bad = record()
    del bad["notes"]

    assert any("notes" in p for p in problems(bad))


def test_every_status_is_accepted():
    for status in STATUSES:
        assert problems(record(status=status)) == []


def test_not_a_record_at_all():
    assert problems("nope")
