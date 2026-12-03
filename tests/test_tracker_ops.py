"""The tracker's operations on a loaded db: upsert from a Job analysis, status, cover letter, company research,
Evidence bank, Screening prep, contacts, edits, No answer."""

from datetime import date
from pathlib import Path

import pytest
from tracker_fakes import FOLDER, ID, TODAY, lead, payload, record, write_db

from ieakaso.tracker import (
    InvalidRecordError,
    RecordNotFoundError,
    add_contact,
    load,
    no_answer_suggestions,
    problems,
    save,
    set_company_research,
    set_cover_letter,
    set_evidence_bank,
    set_personal_motivation,
    set_prep,
    set_status,
    update_record,
    upsert_from_analysis,
)
from ieakaso.tracker.ops import PAYLOAD_KEYS


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "db" / "ieakaso_db.json"


def test_a_new_application_becomes_a_lead(db_path: Path):
    db = load(db_path)

    rec, created = upsert_from_analysis(db, payload(), TODAY)

    assert created
    assert db.records == [rec]
    assert rec["status"] == "lead"
    assert rec["status_history"] == [{"status": "lead", "on": "2026-10-15"}]
    assert rec["created_at"] == "2026-10-15"
    assert rec["analysis"]["on"] == "2026-10-10"
    assert rec["stage"] == 0 and rec["stages"] == []
    assert rec["applied_on"] is None and rec["salary_expectation"] is None and rec["cover_letter"] is None
    assert rec["cv_version"] is None
    assert rec["source"]["form_url"] is None
    assert rec["notes"] == ""
    assert problems(rec) == []


def test_the_analysis_date_defaults_to_today(db_path: Path):
    data = payload()
    del data["analysis"]["on"]

    rec, _ = upsert_from_analysis(load(db_path), data, TODAY)

    assert rec["analysis"]["on"] == "2026-10-15"


def test_optional_fields_of_the_payload_may_be_left_out(db_path: Path):
    data = payload()
    for key in ("home_office", "location", "contacts"):
        del data[key]
    del data["source"]["board"], data["source"]["board_url"]

    rec, _ = upsert_from_analysis(load(db_path), data, TODAY)

    assert rec["location"] == {"city": None, "country": None}
    assert rec["home_office"] is None and rec["contacts"] == []
    assert rec["source"]["board"] is None and rec["source"]["board_url"] is None


def test_contacts_in_the_payload_are_kept_on_a_new_record(db_path: Path):
    contact = {"contact_type": "recruiter", "name": "Jane Doe", "linkedin_url": None, "email": "j@acme.example"}

    rec, _ = upsert_from_analysis(load(db_path), payload(contacts=[contact]), TODAY)

    assert rec["contacts"] == [contact]


def test_an_invalid_payload_changes_nothing(db_path: Path):
    db = load(db_path)

    with pytest.raises(InvalidRecordError):
        upsert_from_analysis(db, payload(analysis={"doc": "x.md", "score": 500, "verdict": "Apply"}), TODAY)
    assert db.records == []


@pytest.mark.parametrize(
    "key", ["status", "stage", "stages", "notes", "salary_expectation", "cover_letter", "company_research"]
)
def test_the_payload_cannot_set_what_the_analyzer_does_not_own(db_path: Path, key: str):
    with pytest.raises(InvalidRecordError):
        upsert_from_analysis(load(db_path), payload(**{key: "x"}), TODAY)


def test_a_missing_required_payload_field_is_reported(db_path: Path):
    data = payload()
    del data["company"]

    with pytest.raises(InvalidRecordError, match="company"):
        upsert_from_analysis(load(db_path), data, TODAY)


def test_a_rerun_updates_the_analysis_only(db_path: Path):
    write_db(db_path, record())
    db = load(db_path)
    again = payload(
        analysis={"on": "2026-10-20", "doc": f"{FOLDER}/{ID}_job-analysis.md", "score": 91, "verdict": "Top applicant"}
    )

    rec, created = upsert_from_analysis(db, again, date(2026, 10, 20))

    assert not created
    assert len(db.records) == 1
    assert rec["analysis"]["score"] == 91 and rec["analysis"]["verdict"] == "Top applicant"
    assert rec["analysis"]["on"] == "2026-10-20"
    assert rec["created_at"] == "2026-10-10"
    assert {k: v for k, v in rec.items() if k != "analysis"} == {k: v for k, v in record().items() if k != "analysis"}


def test_a_rerun_never_overwrites_a_value_already_there(db_path: Path):
    write_db(db_path, record())
    db = load(db_path)
    again = payload(
        company="ACME GmbH",
        position="Other",
        home_office="fully remote",
        location={"city": "Munich", "country": "DE"},
        source={"board": "Indeed", "board_url": "https://indeed.example/1", "job_ad": "other/ad.md"},
    )

    rec, _ = upsert_from_analysis(db, again, TODAY)

    assert rec["company"] == "Acme" and rec["position"] == "Senior Backend Engineer"
    assert rec["home_office"] == "twice a week in the office"
    assert rec["location"] == {"city": "Berlin", "country": "DE"}
    assert rec["source"]["board"] == "LinkedIn"
    assert rec["source"]["board_url"] == "https://www.linkedin.com/jobs/view/123"
    assert rec["source"]["job_ad"] == f"{FOLDER}/{ID}_job-ad.md"


def test_a_rerun_fills_fields_still_empty(db_path: Path):
    existing = lead(home_office=None, location={"city": None, "country": "DE"})
    existing["source"].update(board=None, board_url=None)
    write_db(db_path, existing)

    rec, _ = upsert_from_analysis(load(db_path), payload(), TODAY)

    assert rec["home_office"] == "twice a week"
    assert rec["location"] == {"city": "Berlin", "country": "DE"}
    assert rec["source"]["board"] == "LinkedIn"
    assert rec["source"]["board_url"] == "https://www.linkedin.com/jobs/view/123"


def test_a_rerun_never_touches_status_stage_stages_contacts_notes_or_salary(db_path: Path):
    mine = record(notes="called them", status="interviewing")
    write_db(db_path, mine)
    new_contact = {"contact_type": "other", "name": "Bob", "linkedin_url": None, "email": None}

    rec, _ = upsert_from_analysis(load(db_path), payload(contacts=[new_contact]), TODAY)

    for key in ("status", "status_history", "stage", "stages", "contacts", "notes", "salary_expectation"):
        assert rec[key] == mine[key], key


def test_set_status_appends_to_the_history(db_path: Path):
    write_db(db_path, lead())
    db = load(db_path)

    rec = set_status(db, ID, "desisted", date(2026, 10, 16))

    assert rec["status"] == "desisted"
    assert rec["status_history"] == [{"status": "lead", "on": "2026-10-10"}, {"status": "desisted", "on": "2026-10-16"}]
    assert rec["applied_on"] is None


def test_applied_fills_an_empty_applied_on_with_today(db_path: Path):
    write_db(db_path, lead())

    rec = set_status(load(db_path), ID, "applied", TODAY)

    assert rec["applied_on"] == "2026-10-15"


def test_applied_keeps_an_applied_on_already_there(db_path: Path):
    write_db(db_path, lead(applied_on="2026-10-12"))

    rec = set_status(load(db_path), ID, "applied", TODAY)

    assert rec["applied_on"] == "2026-10-12"


def test_any_status_can_be_set_from_any_status(db_path: Path):
    write_db(db_path, record(status="offer"))

    rec = set_status(load(db_path), ID, "lead", TODAY)

    assert rec["status"] == "lead"


def test_setting_the_same_status_changes_nothing(db_path: Path):
    write_db(db_path, record())

    rec = set_status(load(db_path), ID, "applied", TODAY)

    assert rec == record()


def test_an_unknown_status_is_refused(db_path: Path):
    write_db(db_path, lead())
    db = load(db_path)

    with pytest.raises(InvalidRecordError):
        set_status(db, ID, "ghosted", TODAY)
    assert db.records == [lead()]


def test_an_unknown_record_is_reported(db_path: Path):
    with pytest.raises(RecordNotFoundError):
        set_status(load(db_path), "nope", "applied", TODAY)
    with pytest.raises(RecordNotFoundError):
        set_cover_letter(load(db_path), "nope", "a.md")


def test_set_cover_letter(db_path: Path):
    write_db(db_path, lead())

    rec = set_cover_letter(load(db_path), ID, f"{FOLDER}/{ID}_cover-letter.md")

    assert rec["cover_letter"] == f"{FOLDER}/{ID}_cover-letter.md"
    assert problems(rec) == []


def test_set_cover_letter_overwrites_the_previous_path(db_path: Path):
    write_db(db_path, record())

    rec = set_cover_letter(load(db_path), ID, "output/other.md")

    assert rec["cover_letter"] == "output/other.md"


def test_set_cover_letter_refuses_a_path_outside_the_repo(db_path: Path):
    write_db(db_path, record())

    with pytest.raises(InvalidRecordError):
        set_cover_letter(load(db_path), ID, "/etc/passwd")


# update_record: the candidate's edits from the viewer


def test_update_record_changes_editable_fields(db_path: Path):
    write_db(db_path, record())

    rec = update_record(
        load(db_path),
        ID,
        {"company": "Acme GmbH", "notes": "n", "stage": 2, "contacts": [], "home_office": None},
        TODAY,
    )

    assert (rec["company"], rec["notes"], rec["stage"], rec["contacts"], rec["home_office"]) == (
        "Acme GmbH",
        "n",
        2,
        [],
        None,
    )


def test_update_record_edits_the_editable_source_fields_only(db_path: Path):
    write_db(db_path, record())

    rec = update_record(load(db_path), ID, {"source": {"form_url": "https://x.example/apply"}}, TODAY)

    assert rec["source"]["form_url"] == "https://x.example/apply"
    assert rec["source"]["board"] == "LinkedIn"
    with pytest.raises(InvalidRecordError):
        update_record(load(db_path), ID, {"source": {"job_ad": "other.md"}}, TODAY)


@pytest.mark.parametrize(
    "changes",
    [
        {"id": "x"},
        {"created_at": "2026-01-01"},
        {"analysis": {"on": "2026-01-01", "doc": "a", "score": 1, "verdict": "Apply"}},
        {"status_history": []},
        {"cover_letter": "x.md"},
        {"company_research": "x.md"},
        {"evidence_bank": "x.md"},
        {"preps": [{"stage": "hiring-manager", "path": "x.md"}]},
        {"surprise": 1},
    ],
)
def test_update_record_refuses_what_is_not_editable(db_path: Path, changes: dict):
    write_db(db_path, record())
    db = load(db_path)

    with pytest.raises(InvalidRecordError):
        update_record(db, ID, changes, TODAY)
    assert db.records == [record()]


def test_update_record_refuses_an_invalid_result_and_leaves_the_record(db_path: Path):
    write_db(db_path, record())
    db = load(db_path)

    with pytest.raises(InvalidRecordError):
        update_record(db, ID, {"stage": 5}, TODAY)
    with pytest.raises(InvalidRecordError):
        update_record(db, ID, {"stages": []}, TODAY)  # stage 1 would exceed 0 stages
    assert db.records == [record()]


def test_update_record_status_goes_through_set_status(db_path: Path):
    write_db(db_path, lead())

    rec = update_record(load(db_path), ID, {"status": "applied", "notes": "sent"}, TODAY)

    assert rec["status"] == "applied" and rec["applied_on"] == "2026-10-15"
    assert rec["status_history"][-1] == {"status": "applied", "on": "2026-10-15"}
    assert rec["notes"] == "sent"


def test_update_record_applied_on_given_with_applied_wins_over_today(db_path: Path):
    write_db(db_path, lead())

    rec = update_record(load(db_path), ID, {"status": "applied", "applied_on": "2026-10-13"}, TODAY)

    assert rec["applied_on"] == "2026-10-13"


# No answer suggestions


def test_no_answer_suggestions_are_applied_records_more_than_30_days_old(db_path: Path):
    write_db(
        db_path,
        record(id="old", applied_on="2026-09-14"),  # 31 days
        record(id="edge", applied_on="2026-09-15"),  # 30 days: not yet
        record(id="new", applied_on="2026-10-10"),
        record(id="interviewing", status="interviewing", applied_on="2026-08-01"),
        record(id="lead", status="lead", applied_on=None),
        record(id="no-date", applied_on=None),
    )

    found = no_answer_suggestions(load(db_path), TODAY)

    assert [r["id"] for r in found] == ["old"]


def test_set_company_research(db_path: Path):
    write_db(db_path, lead())

    rec = set_company_research(load(db_path), ID, f"{FOLDER}/{ID}_company-research.md")

    assert rec["company_research"] == f"{FOLDER}/{ID}_company-research.md"
    assert problems(rec) == []


def test_set_company_research_refuses_a_path_outside_the_repo_and_an_unknown_id(db_path: Path):
    write_db(db_path, lead())

    with pytest.raises(InvalidRecordError):
        set_company_research(load(db_path), ID, "../outside.md")
    with pytest.raises(RecordNotFoundError):
        set_company_research(load(db_path), "nope", "a.md")


def test_a_new_lead_has_no_company_research(db_path: Path):
    rec, _ = upsert_from_analysis(load(db_path), payload(), TODAY)

    assert rec["company_research"] is None


def test_set_evidence_bank(db_path: Path):
    write_db(db_path, lead())

    rec = set_evidence_bank(load(db_path), ID, f"{FOLDER}/{ID}_evidence-bank.md")

    assert rec["evidence_bank"] == f"{FOLDER}/{ID}_evidence-bank.md"
    assert problems(rec) == []


def test_set_evidence_bank_refuses_a_path_outside_the_repo_and_an_unknown_id(db_path: Path):
    write_db(db_path, lead())

    with pytest.raises(InvalidRecordError):
        set_evidence_bank(load(db_path), ID, "../outside.md")
    with pytest.raises(RecordNotFoundError):
        set_evidence_bank(load(db_path), "nope", "a.md")


def test_a_new_lead_has_no_evidence_bank_and_the_payload_can_not_set_one(db_path: Path):
    rec, _ = upsert_from_analysis(load(db_path), payload(), TODAY)

    assert rec["evidence_bank"] is None
    with pytest.raises(InvalidRecordError):
        upsert_from_analysis(load(db_path), payload(evidence_bank="x.md"), TODAY)


def test_a_rerun_never_touches_the_evidence_bank(db_path: Path):
    write_db(db_path, lead(evidence_bank=f"{FOLDER}/{ID}_evidence-bank.md"))

    rec, _ = upsert_from_analysis(load(db_path), payload(), TODAY)

    assert rec["evidence_bank"] == f"{FOLDER}/{ID}_evidence-bank.md"


def test_a_rerun_never_touches_the_personal_motivation(db_path: Path):
    write_db(db_path, lead(personal_motivation="I want to work on payments."))

    rec, _ = upsert_from_analysis(load(db_path), payload(), TODAY)

    assert rec["personal_motivation"] == "I want to work on payments."


def test_a_new_record_has_no_personal_motivation(db_path: Path):
    rec, created = upsert_from_analysis(load(db_path), payload(), TODAY)

    assert created and rec["personal_motivation"] is None
    assert "personal_motivation" not in PAYLOAD_KEYS


def test_the_payload_can_not_set_the_personal_motivation(db_path: Path):
    with pytest.raises(InvalidRecordError):
        upsert_from_analysis(load(db_path), payload(personal_motivation="x"), TODAY)


def test_set_personal_motivation_trims_and_saves_it(db_path: Path):
    write_db(db_path, lead())
    db = load(db_path)

    rec = set_personal_motivation(db, ID, "  I like the mission.\n")
    save(db)

    assert rec["personal_motivation"] == "I like the mission."
    assert load(db_path).find(ID)["personal_motivation"] == "I like the mission."


def test_set_personal_motivation_refuses_empty_text_and_unknown_ids(db_path: Path):
    write_db(db_path, lead())
    db = load(db_path)

    with pytest.raises(InvalidRecordError):
        set_personal_motivation(db, ID, " \n")
    with pytest.raises(RecordNotFoundError):
        set_personal_motivation(db, "nope", "x")
    assert db.find(ID)["personal_motivation"] is None


def test_clear_personal_motivation_sets_it_to_null(db_path: Path):
    write_db(db_path, lead(personal_motivation="I like the mission."))
    db = load(db_path)

    rec = set_personal_motivation(db, ID, None)
    save(db)

    assert rec["personal_motivation"] is None
    assert load(db_path).find(ID)["personal_motivation"] is None


def test_clear_personal_motivation_refuses_an_unknown_id(db_path: Path):
    write_db(db_path, lead())

    with pytest.raises(RecordNotFoundError):
        set_personal_motivation(load(db_path), "nope", None)


SCREENING = f"{FOLDER}/{ID}_screening-prep.md"
HIRING_MANAGER = f"{FOLDER}/{ID}_hiring-manager-prep.md"


def test_set_prep_adds_one_entry_per_stage_in_the_order_they_come(db_path: Path):
    write_db(db_path, lead())
    db = load(db_path)

    set_prep(db, ID, "recruiter-screening", SCREENING)
    rec = set_prep(db, ID, "hiring-manager", HIRING_MANAGER)

    assert rec["preps"] == [
        {"stage": "recruiter-screening", "path": SCREENING},
        {"stage": "hiring-manager", "path": HIRING_MANAGER},
    ]
    assert problems(rec) == []


def test_set_prep_replaces_the_path_of_a_stage_already_there_in_its_place(db_path: Path):
    write_db(
        db_path,
        lead(
            preps=[
                {"stage": "recruiter-screening", "path": "old.md"},
                {"stage": "hiring-manager", "path": HIRING_MANAGER},
            ]
        ),
    )

    rec = set_prep(load(db_path), ID, "recruiter-screening", SCREENING)

    assert rec["preps"] == [
        {"stage": "recruiter-screening", "path": SCREENING},
        {"stage": "hiring-manager", "path": HIRING_MANAGER},
    ]


@pytest.mark.parametrize(
    ("stage", "path"), [("recruiter-screening", "../outside.md"), ("Hiring Manager", "a.md"), ("", "a.md")]
)
def test_set_prep_refuses_a_bad_stage_or_a_path_outside_the_repo(db_path: Path, stage: str, path: str):
    write_db(db_path, lead())

    with pytest.raises(InvalidRecordError):
        set_prep(load(db_path), ID, stage, path)
    assert load(db_path).records == [lead()]


def test_set_prep_refuses_an_unknown_id(db_path: Path):
    write_db(db_path, lead())

    with pytest.raises(RecordNotFoundError):
        set_prep(load(db_path), "nope", "recruiter-screening", "a.md")


def test_a_new_lead_has_no_preps_and_a_rerun_never_touches_them(db_path: Path):
    rec, _ = upsert_from_analysis(load(db_path), payload(), TODAY)
    assert rec["preps"] == []
    with pytest.raises(InvalidRecordError):
        upsert_from_analysis(load(db_path), payload(preps=[]), TODAY)

    write_db(db_path, lead(preps=[{"stage": "recruiter-screening", "path": SCREENING}]))
    rec, _ = upsert_from_analysis(load(db_path), payload(), TODAY)

    assert rec["preps"] == [{"stage": "recruiter-screening", "path": SCREENING}]


def test_a_new_lead_has_no_mock_interviews_and_a_rerun_never_touches_them(db_path: Path):
    rec, _ = upsert_from_analysis(load(db_path), payload(), TODAY)
    assert rec["mock_interviews"] == []

    write_db(db_path, lead(mock_interviews=[f"{FOLDER}/{ID}_mock-interview-01.md"]))
    rec, _ = upsert_from_analysis(load(db_path), payload(), TODAY)

    assert rec["mock_interviews"] == [f"{FOLDER}/{ID}_mock-interview-01.md"]


# contacts


def test_add_contact_appends_a_contact(db_path: Path):
    write_db(db_path, lead())

    rec, added = add_contact(load(db_path), ID, "recruiter", " Ana Lima ", "https://www.linkedin.com/in/analima", None)

    assert added is True
    assert rec["contacts"] == [
        {
            "contact_type": "recruiter",
            "name": "Ana Lima",
            "linkedin_url": "https://www.linkedin.com/in/analima",
            "email": None,
        }
    ]


@pytest.mark.parametrize(
    ("name", "linkedin_url"),
    [
        ("jane doe", None),
        ("Someone Else", "https://www.linkedin.com/in/janedoe/"),
    ],
)
def test_add_contact_skips_a_contact_with_the_same_name_or_linkedin_url(db_path: Path, name, linkedin_url):
    write_db(db_path, record())
    before = load(db_path).find(ID)["contacts"]

    rec, added = add_contact(load(db_path), ID, "recruiter", name, linkedin_url, None)

    assert added is False
    assert rec["contacts"] == before


def test_add_contact_refuses_a_bad_type_an_empty_name_and_an_unknown_id(db_path: Path):
    write_db(db_path, lead())

    with pytest.raises(InvalidRecordError):
        add_contact(load(db_path), ID, "friend", "Ana", None, None)
    with pytest.raises(InvalidRecordError):
        add_contact(load(db_path), ID, "recruiter", "  ", None, None)
    with pytest.raises(RecordNotFoundError):
        add_contact(load(db_path), "nope", "recruiter", "Ana", None, None)
