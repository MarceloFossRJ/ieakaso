"""The tracker command: upsert, set-cover-letter, set-company-research, set-evidence-bank, set-prep, add-contact, set-status, show, exit codes 0-4. Fake repo, injected today."""

import io
import json
from pathlib import Path

import pytest
from tracker_fakes import FOLDER, ID, TODAY, cv_version, lead, payload, write_db

from ieakaso.tracker import cli


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "repo"


def db_file(root: Path) -> Path:
    return root / "db" / "ieakaso_db.json"


def run(root: Path, *argv: str, stdin: str = "") -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(["--root", str(root), *argv], today=TODAY, stdin=io.StringIO(stdin), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def test_upsert_from_the_json_argument_creates_the_db_and_the_record(root: Path):
    code, out, err = run(root, "upsert", "--json", json.dumps(payload()))

    assert (code, err) == (0, "")
    assert out == f"created {ID}\n"
    data = json.loads(db_file(root).read_text())
    assert data["meta"] == {"schema_version": 8}
    assert data["records"][0]["status"] == "lead"


def test_upsert_reads_stdin_without_the_json_argument(root: Path):
    code, out, _ = run(root, "upsert", stdin=json.dumps(payload()))

    assert code == 0 and out == f"created {ID}\n"


def test_upsert_again_says_updated(root: Path):
    run(root, "upsert", "--json", json.dumps(payload()))

    code, out, _ = run(root, "upsert", "--json", json.dumps(payload()))

    assert code == 0 and out == f"updated {ID}\n"
    assert len(json.loads(db_file(root).read_text())["records"]) == 1


def test_exit_1_when_the_payload_is_not_valid(root: Path):
    code, out, err = run(root, "upsert", "--json", json.dumps(payload(company="")))

    assert (code, out) == (1, "")
    assert "company" in err
    assert not db_file(root).exists()


def test_exit_1_when_the_payload_is_not_json(root: Path):
    code, _, err = run(root, "upsert", "--json", "{nope")

    assert code == 1 and "JSON" in err


def test_exit_2_when_the_db_is_not_valid_json_and_it_is_left_alone(root: Path):
    db_file(root).parent.mkdir(parents=True)
    db_file(root).write_text("{ broken")

    code, out, err = run(root, "upsert", "--json", json.dumps(payload()))

    assert (code, out) == (2, "")
    assert "ieakaso_db.json" in err
    assert db_file(root).read_text() == "{ broken"


def test_set_cover_letter(root: Path):
    write_db(db_file(root), lead())
    path = f"{FOLDER}/{ID}_cover-letter.md"

    code, out, _ = run(root, "set-cover-letter", ID, path)

    assert (code, out) == (0, f"cover letter set for {ID}\n")
    assert json.loads(db_file(root).read_text())["records"][0]["cover_letter"] == path


def test_exit_4_when_the_application_is_not_tracked(root: Path):
    write_db(db_file(root), lead())

    code, _, err = run(root, "set-cover-letter", "nope", "a.md")

    assert code == 4 and "nope" in err


def test_exit_1_for_a_bad_cover_letter_path(root: Path):
    write_db(db_file(root), lead())

    code, _, _ = run(root, "set-cover-letter", ID, "/abs.md")

    assert code == 1


def test_exit_3_when_the_file_changes_while_the_command_runs(root: Path, monkeypatch: pytest.MonkeyPatch):
    write_db(db_file(root), lead())
    real_save = cli.save

    def racing_save(db):
        write_db(db_file(root))  # another process wrote in between
        return real_save(db)

    monkeypatch.setattr(cli, "save", racing_save)

    code, _, err = run(root, "set-cover-letter", ID, "a.md")

    assert code == 3 and "changed" in err


def test_set_company_research(root: Path):
    write_db(db_file(root), lead())
    path = f"{FOLDER}/{ID}_company-research.md"

    code, out, _ = run(root, "set-company-research", ID, path)

    assert (code, out) == (0, f"company research set for {ID}\n")
    assert json.loads(db_file(root).read_text())["records"][0]["company_research"] == path


def test_set_company_research_exits_4_for_an_unknown_id_and_1_for_a_bad_path(root: Path):
    write_db(db_file(root), lead())

    assert run(root, "set-company-research", "nope", "a.md")[0] == 4
    assert run(root, "set-company-research", ID, "/abs.md")[0] == 1


def test_set_evidence_bank(root: Path):
    write_db(db_file(root), lead())
    path = f"{FOLDER}/{ID}_evidence-bank.md"

    code, out, _ = run(root, "set-evidence-bank", ID, path)

    assert (code, out) == (0, f"evidence bank set for {ID}\n")
    assert json.loads(db_file(root).read_text())["records"][0]["evidence_bank"] == path


def test_set_evidence_bank_exits_4_for_an_unknown_id_and_1_for_a_bad_path(root: Path):
    write_db(db_file(root), lead())

    assert run(root, "set-evidence-bank", "nope", "a.md")[0] == 4
    assert run(root, "set-evidence-bank", ID, "/abs.md")[0] == 1


def test_set_prep_sets_the_path_of_one_stage(root: Path):
    write_db(db_file(root), lead())
    path = f"{FOLDER}/{ID}_hiring-manager-prep.md"

    code, out, _ = run(root, "set-prep", ID, "hiring-manager", path)

    assert (code, out) == (0, f"hiring-manager prep set for {ID}\n")
    assert json.loads(db_file(root).read_text())["records"][0]["preps"] == [{"stage": "hiring-manager", "path": path}]


def test_set_prep_exits_4_for_an_unknown_id_and_1_for_a_bad_stage_or_path(root: Path):
    write_db(db_file(root), lead())

    assert run(root, "set-prep", "nope", "hiring-manager", "a.md")[0] == 4
    assert run(root, "set-prep", ID, "hiring-manager", "/abs.md")[0] == 1
    assert run(root, "set-prep", ID, "Hiring Manager", "a.md")[0] == 1


def test_add_mock_interview_appends_each_path_once(root: Path):
    write_db(db_file(root), lead())
    first, second = f"{FOLDER}/{ID}_mock-interview-01.md", f"{FOLDER}/{ID}_mock-interview-02.md"

    assert run(root, "add-mock-interview", ID, first)[:2] == (0, f"mock interview added to {ID}\n")
    assert run(root, "add-mock-interview", ID, second)[:2] == (0, f"mock interview added to {ID}\n")
    assert run(root, "add-mock-interview", ID, first)[:2] == (0, f"mock interview already on {ID}\n")
    assert json.loads(db_file(root).read_text())["records"][0]["mock_interviews"] == [first, second]


def test_add_mock_interview_exits_4_for_an_unknown_id_and_1_for_a_bad_path(root: Path):
    write_db(db_file(root), lead())

    assert run(root, "add-mock-interview", "nope", "a.md")[0] == 4
    assert run(root, "add-mock-interview", ID, "../outside.md")[0] == 1


def test_add_contact_adds_it_once(root: Path):
    write_db(db_file(root), lead())
    argv = (
        "add-contact",
        ID,
        "--type",
        "recruiter",
        "--name",
        "Ana Lima",
        "--linkedin",
        "https://www.linkedin.com/in/analima",
    )

    first = run(root, *argv)
    second = run(root, *argv)

    assert first == (0, f"added contact to {ID}\n", "")
    assert second == (0, f"contact already on {ID}\n", "")
    contacts = json.loads(db_file(root).read_text())["records"][0]["contacts"]
    assert contacts == [
        {
            "contact_type": "recruiter",
            "name": "Ana Lima",
            "linkedin_url": "https://www.linkedin.com/in/analima",
            "email": None,
        }
    ]


def test_add_contact_exits_4_for_an_unknown_id_and_1_for_a_bad_type(root: Path):
    write_db(db_file(root), lead())

    assert run(root, "add-contact", "nope", "--type", "recruiter", "--name", "Ana")[0] == 4
    assert run(root, "add-contact", ID, "--type", "friend", "--name", "Ana")[0] == 1


def test_show_prints_the_record_as_json(root: Path):
    write_db(db_file(root), lead())

    code, out, _ = run(root, "show", ID)

    assert code == 0
    assert json.loads(out) == lead()
    assert run(root, "show", "nope")[0] == 4


def test_set_status_changes_the_status_and_its_history(root: Path):
    write_db(db_file(root), lead(status="applied", applied_on="2026-10-12"))

    code, out, _ = run(root, "set-status", ID, "interviewing")

    assert (code, out) == (0, f"status interviewing set for {ID}\n")
    rec = json.loads(db_file(root).read_text())["records"][0]
    assert rec["status"] == "interviewing"
    assert rec["status_history"][-1] == {"status": "interviewing", "on": TODAY.isoformat()}


def test_set_status_exits_1_for_an_unknown_status_and_4_for_an_unknown_id(root: Path):
    write_db(db_file(root), lead())

    assert run(root, "set-status", ID, "hired")[0] == 1
    assert run(root, "set-status", "nope", "interviewing")[0] == 4


def test_a_version_1_db_is_backfilled_from_the_repo_and_saved_as_version_5(root: Path):
    rec = lead(company_research=f"{FOLDER}/{ID}_company-research.md")
    write_db(
        db_file(root),
        {
            k: v
            for k, v in rec.items()
            if k
            not in (
                "company_research",
                "cv_version",
                "personal_motivation",
                "evidence_bank",
                "preps",
                "mock_interviews",
            )
        },
        version=1,
    )
    (root / rec["company_research"]).parent.mkdir(parents=True, exist_ok=True)
    (root / rec["company_research"]).write_text("x")

    code, _, _ = run(root, "set-cover-letter", ID, f"{FOLDER}/{ID}_cover-letter.md")

    data = json.loads(db_file(root).read_text())
    assert code == 0 and data["meta"] == {"schema_version": 8}
    assert data["records"][0]["company_research"] == rec["company_research"]


# CV versions

MAIN = "cv_2026-10-01"
TAILORED = "cv_2026-10-09"


def with_versions(root: Path, *records: dict) -> None:
    write_db(
        db_file(root),
        *records,
        cv_versions=[
            cv_version(),
            cv_version(id=TAILORED, label="cv_for_acme", captured_at="2026-10-09", tailored_for=ID),
        ],
    )


def test_cv_versions_lists_them_with_the_current_one_marked(root: Path):
    with_versions(root, lead())

    code, out, _ = run(root, "cv-versions")

    assert code == 0
    assert out.splitlines() == [
        f"{MAIN}\tcv_en_333\t2026-10-01\t-\tcurrent",
        f"{TAILORED}\tcv_for_acme\t2026-10-09\t{ID}\t-",
    ]


def test_cv_versions_with_no_db_prints_nothing(root: Path):
    assert run(root, "cv-versions") == (0, "", "")


def test_applications_lists_id_status_company_position_and_version(root: Path):
    with_versions(root, lead(), lead(id="b_c_2026-10-11", company="B", position="C", status="applied", cv_version=MAIN))

    code, out, _ = run(root, "applications")

    assert code == 0
    assert out.splitlines() == [
        f"{ID}\tlead\tAcme\tSenior Backend Engineer\t-",
        f"b_c_2026-10-11\tapplied\tB\tC\t{MAIN}",
    ]


def test_set_cv_version_on_an_application(root: Path):
    with_versions(root, lead())

    code, out, _ = run(root, "set-cv-version", ID, TAILORED)

    assert (code, out) == (0, f"cv version {TAILORED} set for {ID}\n")
    assert json.loads(db_file(root).read_text())["records"][0]["cv_version"] == TAILORED


def test_set_cv_version_none_clears_it(root: Path):
    with_versions(root, lead(cv_version=MAIN))

    assert run(root, "set-cv-version", ID, "none")[0] == 0
    assert json.loads(db_file(root).read_text())["records"][0]["cv_version"] is None


def test_set_cv_version_exits_4_for_an_unknown_application_or_version_and_1_for_a_foreign_tailored_cv(root: Path):
    with_versions(root, lead(), lead(id="b_c_2026-10-11"))

    assert run(root, "set-cv-version", "nope", MAIN)[0] == 4
    assert run(root, "set-cv-version", ID, "cv_2030-01-01")[0] == 4
    assert run(root, "set-cv-version", "b_c_2026-10-11", TAILORED)[0] == 1


def test_set_cv_label(root: Path):
    with_versions(root, lead())

    code, out, _ = run(root, "set-cv-label", MAIN, "Main CV")

    assert (code, out) == (0, f"cv version {MAIN} labelled 'Main CV'\n")
    assert json.loads(db_file(root).read_text())["cv_versions"][0]["label"] == "Main CV"
    assert run(root, "set-cv-label", MAIN, " ")[0] == 1
    assert run(root, "set-cv-label", "cv_2030-01-01", "x")[0] == 4


# Personal motivation


def test_set_personal_motivation_reads_the_text_from_stdin_and_trims_it(root: Path):
    write_db(db_file(root), lead())

    code, out, _ = run(root, "set-personal-motivation", ID, stdin="  I like the mission.\n\n")

    assert (code, out) == (0, f"personal motivation set for {ID}:\nI like the mission.\n")
    assert json.loads(db_file(root).read_text())["records"][0]["personal_motivation"] == "I like the mission."


def test_set_personal_motivation_exits_1_for_empty_text_and_4_for_an_unknown_id(root: Path):
    write_db(db_file(root), lead())

    assert run(root, "set-personal-motivation", ID, stdin=" \n")[0] == 1
    assert run(root, "set-personal-motivation", "nope", stdin="x")[0] == 4
    assert json.loads(db_file(root).read_text())["records"][0]["personal_motivation"] is None


def test_personal_motivation_prints_the_text_or_nothing(root: Path):
    write_db(db_file(root), lead(personal_motivation="I like the mission."), lead(id="b_c_2026-10-11"))

    assert run(root, "personal-motivation", ID)[:2] == (0, "I like the mission.\n")
    assert run(root, "personal-motivation", "b_c_2026-10-11")[:2] == (0, "")


def test_personal_motivation_exits_4_for_an_unknown_id(root: Path):
    write_db(db_file(root), lead())

    assert run(root, "personal-motivation", "nope")[0] == 4


def test_set_personal_motivation_clear_removes_it_and_reads_no_stdin(root: Path):
    write_db(db_file(root), lead(personal_motivation="I like the mission."))

    code, out, _ = run(root, "set-personal-motivation", ID, "--clear")

    assert (code, out) == (0, f"personal motivation cleared for {ID}\n")
    assert json.loads(db_file(root).read_text())["records"][0]["personal_motivation"] is None


def test_set_personal_motivation_clear_exits_4_for_an_unknown_id(root: Path):
    write_db(db_file(root), lead())

    assert run(root, "set-personal-motivation", "nope", "--clear")[0] == 4


class Terminal(io.StringIO):
    """A stdin that is a terminal: reading it would wait for the candidate to type."""

    def isatty(self) -> bool:
        return True

    def read(self, *args) -> str:
        raise AssertionError("read a terminal")


def run_with(root: Path, stdin: io.StringIO, *argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    return (
        cli.main(["--root", str(root), *argv], today=TODAY, stdin=stdin, out=out, err=err),
        out.getvalue(),
        err.getvalue(),
    )


def test_set_personal_motivation_refuses_a_terminal_instead_of_waiting_for_input(root: Path):
    write_db(db_file(root), lead())

    code, _, err = run_with(root, Terminal(), "set-personal-motivation", ID)

    assert code == 1 and "stdin" in err
    assert json.loads(db_file(root).read_text())["records"][0]["personal_motivation"] is None


def test_set_personal_motivation_clear_with_a_terminal_reads_nothing(root: Path):
    write_db(db_file(root), lead(personal_motivation="I like the mission."))

    code, _, _ = run_with(root, Terminal(), "set-personal-motivation", ID, "--clear")

    assert code == 0
    assert json.loads(db_file(root).read_text())["records"][0]["personal_motivation"] is None


def test_set_personal_motivation_clear_refuses_piped_text(root: Path):
    write_db(db_file(root), lead(personal_motivation="I like the mission."))

    code, _, err = run(root, "set-personal-motivation", ID, "--clear", stdin="A new text.\n")

    assert code == 1 and "--clear" in err
    assert json.loads(db_file(root).read_text())["records"][0]["personal_motivation"] == "I like the mission."
