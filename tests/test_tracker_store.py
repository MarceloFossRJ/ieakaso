"""The tracker's store: load and save of db/ieakaso_db.json, on temp files."""

import json
from pathlib import Path

import pytest
from tracker_fakes import FOLDER, ID, cv_version, lead, record, write_db

from ieakaso.tracker import ConflictError, InvalidDbError, InvalidRecordError, load, save


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "db" / "ieakaso_db.json"


def test_a_missing_file_loads_as_empty(db_path: Path):
    db = load(db_path)

    assert db.records == []
    assert db.error is None
    assert not db_path.exists()


def test_the_first_save_creates_the_file_and_its_folder(db_path: Path):
    save(load(db_path))

    assert json.loads(db_path.read_text()) == {"meta": {"schema_version": 8}, "cv_versions": [], "records": []}


def test_records_round_trip(db_path: Path):
    write_db(db_path, record(), lead(id="b_c_2026-10-11"))

    db = load(db_path)
    save(db)

    assert [r["id"] for r in load(db_path).records] == [record()["id"], "b_c_2026-10-11"]
    assert load(db_path).records[0] == record()


def test_save_leaves_no_temp_file_behind(db_path: Path):
    write_db(db_path, record())
    save(load(db_path))

    assert [p.name for p in db_path.parent.iterdir()] == ["ieakaso_db.json"]


def test_invalid_json_is_reported_and_never_overwritten(db_path: Path):
    db_path.parent.mkdir(parents=True)
    db_path.write_text("{ not json")

    db = load(db_path)

    assert db.error and "ieakaso_db.json" in db.error
    with pytest.raises(InvalidDbError):
        save(db)
    assert db_path.read_text() == "{ not json"


@pytest.mark.parametrize("text", ["{}", "[]", '{"meta": {}, "records": {}}', '{"records": []}'])
def test_json_that_is_not_a_tracker_file_is_an_error(db_path: Path, text: str):
    db_path.parent.mkdir(parents=True)
    db_path.write_text(text)

    assert load(db_path).error


def test_a_file_with_an_invalid_record_is_an_error_naming_it(db_path: Path):
    write_db(db_path, record(status="ghosted"))

    assert "acme_senior" in (load(db_path).error or "")


def test_save_refuses_when_the_file_changed_since_it_was_read(db_path: Path):
    write_db(db_path, record())
    db = load(db_path)

    write_db(db_path, record(), lead(id="b_c_2026-10-11"))

    with pytest.raises(ConflictError):
        save(db)
    assert len(load(db_path).records) == 2


def test_save_refuses_when_the_file_appeared_since_it_was_read_as_missing(db_path: Path):
    db = load(db_path)
    write_db(db_path, record())

    with pytest.raises(ConflictError):
        save(db)


def test_save_after_save_is_not_a_conflict(db_path: Path):
    db = load(db_path)
    save(db)
    db.records.append(record())
    save(db)

    assert len(load(db_path).records) == 1


def test_save_validates_every_record_and_writes_nothing_when_one_is_invalid(db_path: Path):
    write_db(db_path, record())
    before = db_path.read_text()
    db = load(db_path)
    db.records.append(record(id="x", status="nope"))

    with pytest.raises(InvalidRecordError):
        save(db)
    assert db_path.read_text() == before


def test_changed_returns_true_only_when_the_file_differs_from_what_was_read(db_path: Path):
    write_db(db_path, record())
    db = load(db_path)
    assert not db.changed_on_disk()

    write_db(db_path)

    assert db.changed_on_disk()


def v1(rec: dict) -> dict:
    """The record as schema_version 1 stored it: no company_research."""
    return {
        key: value
        for key, value in rec.items()
        if key
        not in (
            "company_research",
            "cv_version",
            "personal_motivation",
            "evidence_bank",
            "preps",
            "mock_interviews",
        )
    }


def test_a_version_1_file_is_migrated_on_load_and_written_as_version_5_on_save(db_path: Path):
    write_db(db_path, v1(lead()), version=1)

    db = load(db_path)

    assert db.error is None
    assert db.records == [lead()]
    assert json.loads(db_path.read_text())["meta"]["schema_version"] == 1  # loading alone writes nothing
    save(db)
    assert json.loads(db_path.read_text()) == {"meta": {"schema_version": 8}, "cv_versions": [], "records": [lead()]}


def with_report(root: Path, rec: dict) -> None:
    report = root / rec["company_research"]
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("x")


def test_migration_fills_company_research_when_the_report_is_in_the_given_root(db_path: Path):
    root = db_path.parents[1]
    rec = record()
    with_report(root, rec)
    write_db(db_path, v1(rec), v1(lead(id="b_c_2026-10-11")), version=1)

    records = load(db_path, root=root).records

    assert records[0]["company_research"] == rec["company_research"]
    assert records[1]["company_research"] is None


def test_migration_looks_in_the_given_root_wherever_the_db_is(tmp_path: Path):
    root, elsewhere = tmp_path / "repo", tmp_path / "backup" / "old.json"
    rec = record()
    with_report(root, rec)
    write_db(elsewhere, v1(rec), version=1)

    assert load(elsewhere, root=root).records[0]["company_research"] == rec["company_research"]


def test_without_a_root_migration_sets_null(db_path: Path):
    rec = record()
    with_report(db_path.parents[1], rec)
    write_db(db_path, v1(rec), version=1)

    assert load(db_path).records[0]["company_research"] is None


def test_a_bare_relative_path_is_migrated_without_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    write_db(Path("ieakaso_db.json"), v1(lead()), version=1)

    db = load(Path("ieakaso_db.json"))

    assert db.error is None and db.records == [lead()]


def test_a_migrated_file_can_be_saved_without_a_conflict(db_path: Path):
    write_db(db_path, v1(lead()), version=1)
    db = load(db_path)

    save(db)
    save(db)

    assert load(db_path).records == [lead()]


@pytest.mark.parametrize("version", [0, 9, "8", None])
def test_any_other_schema_version_is_refused_and_left_alone(db_path: Path, version):
    write_db(db_path, lead(), version=version)
    before = db_path.read_text()

    db = load(db_path)

    assert db.error and "schema_version" in db.error
    with pytest.raises(InvalidDbError):
        save(db)
    assert db_path.read_text() == before


def test_an_invalid_version_1_record_is_still_an_error(db_path: Path):
    write_db(db_path, v1(lead(status="nope")), version=1)

    assert "invalid record" in load(db_path).error


def v2(rec: dict) -> dict:
    """The record as schema_version 2 stored it: no cv_version."""
    return {
        key: value
        for key, value in rec.items()
        if key not in ("cv_version", "personal_motivation", "evidence_bank", "preps", "mock_interviews")
    }


def test_a_version_2_file_gets_no_cv_versions_and_a_null_cv_version_on_every_record(db_path: Path):
    db_path.parent.mkdir(parents=True)
    db_path.write_text(
        json.dumps({"meta": {"schema_version": 2}, "records": [v2(record()), v2(lead(id="b_c_2026-10-11"))]})
    )

    db = load(db_path)

    assert db.error is None
    assert db.cv_versions == []
    assert [r["cv_version"] for r in db.records] == [None, None]
    assert json.loads(db_path.read_text())["meta"]["schema_version"] == 2  # loading alone writes nothing
    save(db)
    saved = json.loads(db_path.read_text())
    assert saved["meta"] == {"schema_version": 8} and saved["cv_versions"] == []


def test_cv_versions_round_trip(db_path: Path):
    write_db(db_path, record(cv_version="cv_2026-10-01"), cv_versions=[cv_version(), cv_version(id="cv_2026-10-01_2")])

    db = load(db_path)
    save(db)

    assert db.error is None
    assert [v["id"] for v in load(db_path).cv_versions] == ["cv_2026-10-01", "cv_2026-10-01_2"]


@pytest.mark.parametrize(
    "bad",
    [
        cv_version(label=""),
        cv_version(id="2026-10-01"),
        cv_version(captured_at="yesterday"),
        cv_version(path="/etc/cv.pdf"),
        cv_version(tailored_for=3),
        {key: value for key, value in cv_version().items() if key != "label"},
        {**cv_version(), "extra": 1},
    ],
)
def test_an_invalid_cv_version_is_an_error(db_path: Path, bad: dict):
    write_db(db_path, lead(), cv_versions=[bad])

    assert "cv version" in (load(db_path).error or "").lower()


def test_two_cv_versions_with_the_same_id_are_an_error(db_path: Path):
    write_db(db_path, lead(), cv_versions=[cv_version(), cv_version(label="other")])

    assert "cv_2026-10-01" in (load(db_path).error or "")


def test_a_record_pointing_at_an_unknown_cv_version_is_an_error(db_path: Path):
    write_db(db_path, record(cv_version="cv_2030-01-01"), cv_versions=[cv_version()])

    assert "cv_2030-01-01" in (load(db_path).error or "")


def test_a_record_cv_version_must_be_text_or_null(db_path: Path):
    write_db(db_path, record(cv_version=3))

    assert "cv_version" in (load(db_path).error or "")


def v3(rec: dict) -> dict:
    """The record as schema_version 3 stored it: no personal_motivation."""
    return {
        key: value
        for key, value in rec.items()
        if key not in ("personal_motivation", "evidence_bank", "preps", "mock_interviews")
    }


def test_a_version_3_file_gets_a_null_personal_motivation_on_every_record(db_path: Path):
    write_db(db_path, v3(record()), v3(lead(id="b_c_2026-10-11")), version=3, cv_versions=[cv_version()])

    db = load(db_path)

    assert db.error is None
    assert [r["personal_motivation"] for r in db.records] == [None, None]
    assert db.cv_versions == [cv_version()]
    assert json.loads(db_path.read_text())["meta"]["schema_version"] == 3  # loading alone writes nothing
    save(db)
    assert json.loads(db_path.read_text())["meta"] == {"schema_version": 8}


@pytest.mark.parametrize("bad", [5, "", "  "])
def test_a_personal_motivation_must_be_non_empty_text_or_null(db_path: Path, bad):
    write_db(db_path, lead(personal_motivation=bad))

    assert "personal_motivation" in load(db_path).error


def v4(rec: dict) -> dict:
    """The record as schema_version 4 stored it: no evidence_bank."""
    return {key: value for key, value in rec.items() if key not in ("evidence_bank", "preps", "mock_interviews")}


def test_a_version_4_file_gets_a_null_evidence_bank_on_every_record(db_path: Path):
    write_db(db_path, v4(record()), v4(lead(id="b_c_2026-10-11")), version=4)

    db = load(db_path)

    assert db.error is None
    assert [r["evidence_bank"] for r in db.records] == [None, None]
    assert json.loads(db_path.read_text())["meta"]["schema_version"] == 4  # loading alone writes nothing
    save(db)
    assert json.loads(db_path.read_text())["meta"] == {"schema_version": 8}


def v5(rec: dict) -> dict:
    """The record as schema_version 5 stored it: no screening_prep."""
    return {key: value for key, value in rec.items() if key not in ("preps", "mock_interviews")}


def test_a_version_5_file_gets_no_preps_on_any_record(db_path: Path):
    write_db(db_path, v5(record()), v5(lead(id="b_c_2026-10-11")), version=5)

    db = load(db_path)

    assert db.error is None
    assert [r["preps"] for r in db.records] == [[], []]
    assert json.loads(db_path.read_text())["meta"]["schema_version"] == 5  # loading alone writes nothing
    save(db)
    assert json.loads(db_path.read_text())["meta"] == {"schema_version": 8}


def v7(rec: dict) -> dict:
    """The record as schema_version 7 stored it: one `screening_prep` path or null, no preps."""
    paths = [prep["path"] for prep in rec["preps"] if prep["stage"] == "recruiter-screening"]
    old = {key: value for key, value in rec.items() if key != "preps"}
    old["screening_prep"] = paths[0] if paths else None
    return old


def v6(rec: dict) -> dict:
    """The record as schema_version 6 stored it: no mock_interviews."""
    return {key: value for key, value in v7(rec).items() if key != "mock_interviews"}


def test_a_version_6_file_gets_an_empty_mock_interviews_list_on_every_record(db_path: Path):
    write_db(db_path, v6(record()), v6(lead(id="b_c_2026-10-11")), version=6)

    db = load(db_path)

    assert db.error is None
    assert [r["mock_interviews"] for r in db.records] == [[], []]
    assert json.loads(db_path.read_text())["meta"]["schema_version"] == 6  # loading alone writes nothing
    save(db)
    assert json.loads(db_path.read_text())["meta"] == {"schema_version": 8}


def test_a_version_7_file_moves_its_screening_prep_into_preps(db_path: Path):
    path = f"{FOLDER}/{ID}_screening-prep.md"
    write_db(db_path, v7(record()), v7(lead(id="b_c_2026-10-11")), version=7)

    db = load(db_path)

    assert db.error is None
    assert [r["preps"] for r in db.records] == [[{"stage": "recruiter-screening", "path": path}], []]
    assert all("screening_prep" not in r for r in db.records)
    assert json.loads(db_path.read_text())["meta"]["schema_version"] == 7  # loading alone writes nothing
    save(db)
    assert json.loads(db_path.read_text())["meta"] == {"schema_version": 8}
