"""The cv_tailor command: new, latest, check and render a Tailored CV draft. Fake repos and synthetic CVs only."""

import io
import os
from datetime import datetime
from pathlib import Path

import pytest
from tracker_fakes import cv_version, lead, write_db

from ieakaso.cv_tailor import cli

ID = "acme_senior-backend-engineer_2026-10-10"
NOW = datetime(2026, 12, 9, 14, 3, 11)  # noqa: DTZ001 - drafts are stamped in local time
# sha256("2026-12-09T14:03:11")[:5]
HASH = "afd03"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    write_db(
        root / "db" / "ieakaso_db.json",
        lead(),
        cv_versions=[cv_version(), cv_version(id="cv_2026-11-02", label="jane_cv_en", captured_at="2026-11-02")],
    )
    (root / "output" / "applications" / ID).mkdir(parents=True)
    return root


def run(root: Path, *argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(["--root", str(root), *argv], out=out, err=err, now=NOW)
    return code, out.getvalue(), err.getvalue()


def test_new_names_the_draft_after_the_current_cv_version_and_prints_its_header(root: Path) -> None:
    code, out, err = run(root, "new", ID)

    assert (code, err) == (0, "")
    assert out.splitlines() == [
        f"output/applications/{ID}/jane_cv_en_20261209_{HASH}.md",
        f"> **Application:** {ID} | **CV version:** cv_2026-11-02 (jane_cv_en) | **Drafted:** 2026-12-09T14:03:11",
    ]


def analysed(record_id: str, on: str) -> dict:
    record = lead(id=record_id)
    record["analysis"] = {**record["analysis"], "on": on}
    return record


def test_latest_is_the_application_with_the_most_recent_job_analysis(root: Path) -> None:
    write_db(
        root / "db" / "ieakaso_db.json",
        analysed("a_old_2026-11-01", "2026-11-01"),
        analysed("b_new_2026-12-01", "2026-12-01"),
        analysed("c_mid_2026-11-15", "2026-11-15"),
    )

    assert run(root, "latest") == (0, "b_new_2026-12-01\n", "")


def test_latest_breaks_a_same_day_tie_by_the_most_recently_modified_folder(root: Path) -> None:
    write_db(root / "db" / "ieakaso_db.json", analysed("a_one", "2026-12-01"), analysed("b_two", "2026-12-01"))
    for name, mtime in (("a_one", 2_000_000_000), ("b_two", 1_000_000_000)):
        folder = root / "output" / "applications" / name
        folder.mkdir()
        os.utime(folder, (mtime, mtime))

    assert run(root, "latest") == (0, "a_one\n", "")


def test_latest_without_any_job_analysis_fails(root: Path) -> None:
    write_db(root / "db" / "ieakaso_db.json")

    code, out, err = run(root, "latest")

    assert (code, out) == (2, "")
    assert "No Application" in err


# A synthetic Parsed CV, as messy as the parser's real output: wrapped lines, odd bullets, a page footer.
PARSED_CV = """Jane Example

jane@example.com - +49 170 0000000
Berlin, Germany

Engineering Leadership - Product Delivery

Engineering leader with 15 years in software.
PROFESSIONAL EXPERIENCE

ACME GMBH / May 2022 - Now
Engineering Manager

⋄Grew the payments team from 3 to 8 engineers.
⋄Ran on-call and postmortems.

GLOBEX / Jun 2010 - Apr 2022
Head of Engineering / Sep 2015 - Apr 2022
Software Engineer / Jun 2010 -
Aug 2015

• Cut production incidents by 30%.

EDUCATION
Technical University of Somewhere
Computer science / 2006 - 2010

Curriculum Vitae | Jane Example | 01/10/2026 | Page 1 of 2
"""

DRAFT_BODY = """
# Jane Example

Berlin, Germany · jane@example.com · +49 170 0000000

**Engineering Leadership - Product Delivery**

Engineering leader with 15 years in software, shipping customer-facing products. <!-- src: cv.md summary -->

## Professional experience

### Acme GmbH | May 2022 - Now

#### Engineering Manager

- Grew the payments team from 3 to 8 engineers.
- Ran 24/7 on-call, postmortems and operational reviews. <!-- src: evidence bank, Operational health -->

### Globex | Jun 2010 - Apr 2022

#### Head of Engineering | Sep 2015 - Apr 2022

#### Software Engineer | Jun 2010 - Aug 2015

- Cut production incidents by 30%.

## Education

### Technical University of Somewhere | Computer science | 2006 - 2010
"""


def write_draft(root: Path, body: str = DRAFT_BODY, header: str | None = None, name: str | None = None) -> Path:
    parsed = root / "input" / "parsed-documents" / "cv.md"
    parsed.parent.mkdir(parents=True, exist_ok=True)
    parsed.write_text(PARSED_CV)
    header = header or (
        f"> **Application:** {ID} | **CV version:** cv_2026-11-02 (jane_cv_en) | **Drafted:** 2026-12-09T14:03:11"
    )
    draft = root / "output" / "applications" / ID / (name or f"jane_cv_en_20261209_{HASH}.md")
    draft.write_text(header + "\n" + body)
    return draft


def test_check_passes_a_draft_that_follows_the_template_and_the_parsed_cv(root: Path) -> None:
    draft = write_draft(root)

    assert run(root, "check", str(draft)) == (0, f"draft ok: {draft.name}\n", "")


@pytest.mark.parametrize(
    ("body", "header", "name", "problem"),
    [
        (DRAFT_BODY, "# Jane Example", None, "line 1: the draft must start with its header line"),
        (DRAFT_BODY, None, "jane_cv_en_20261209_00000.md", "the file name must be jane_cv_en_20261209_afd03.md"),
        (DRAFT_BODY.replace("- Cut", "⋄ Cut"), None, None, "line 26: ⋄ is a parser leftover"),
        (DRAFT_BODY.replace("- Cut", "• Cut"), None, None, "line 26: • is a parser leftover"),
        (DRAFT_BODY + "\nCurriculum Vitae | Jane Example | Page 1 of 2\n", None, None, "line 32: a page footer"),
        (DRAFT_BODY + "\n| a | b |\n", None, None, "line 32: tables are not in the template"),
        (DRAFT_BODY + "\n##### Deep\n", None, None, "line 32: ##### is not in the template"),
        (DRAFT_BODY.replace("# Jane Example\n", ""), None, None, "the draft needs one # line, the candidate's name"),
        ("\n### Acme GmbH | May 2022 - Now\n" + DRAFT_BODY, None, None, "line 3: ### before the first ## section"),
        (DRAFT_BODY + "\n<!-- unclosed\n", None, None, "line 32: a source marker must open and close on one line"),
    ],
)
def test_check_lists_where_a_draft_breaks_the_template(
    root: Path, body: str, header: str | None, name: str | None, problem: str
) -> None:
    draft = write_draft(root, body, header, name)

    code, out, err = run(root, "check", str(draft))

    assert (code, err) == (1, "")
    assert problem in out.splitlines()


def test_check_needs_the_draft_in_its_application_folder(root: Path) -> None:
    draft = write_draft(
        root,
        header=(
            "> **Application:** other_app | **CV version:** cv_2026-11-02 (jane_cv_en) | **Drafted:** 2026-12-09T14:03:11"
        ),
    )

    assert f"the header names other_app, but the draft is in {ID}/" in run(root, "check", str(draft))[1]


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("#### Engineering Manager", "#### Senior Engineering Manager", "line 15: Senior Engineering Manager"),
        ("Jun 2010 - Apr 2022", "Jun 2009 - Apr 2022", "line 20: Jun 2009 - Apr 2022"),
        ("### Acme GmbH", "### Initech", "line 13: Initech"),
        ("| Computer science |", "| Physics |", "line 30: Physics"),
        ("# Jane Example", "# Janet Example", "line 3: Janet Example"),
    ],
)
def test_check_refuses_a_heading_part_the_parsed_cv_does_not_hold(root: Path, old: str, new: str, problem: str) -> None:
    draft = write_draft(root, DRAFT_BODY.replace(old, new))

    code, out, _ = run(root, "check", str(draft))

    assert code == 1
    assert f"{problem} is not in the Parsed CV" in out.splitlines()


def test_check_reads_the_parsed_cv_across_its_line_wraps_case_and_dashes(root: Path) -> None:
    # "Software Engineer / Jun 2010 -\nAug 2015" is wrapped in the Parsed CV; "GLOBEX" is upper case there.
    draft = write_draft(root, DRAFT_BODY.replace("Jun 2010 - Aug 2015", "Jun 2010 – Aug 2015"))

    assert run(root, "check", str(draft))[0] == 0


def pdf_pages(pdf: Path) -> list[str]:
    import pymupdf

    with pymupdf.open(pdf) as document:
        assert all(round(page.rect.width) == 595 and round(page.rect.height) == 842 for page in document)  # A4
        return [page.get_text() for page in document]


def flat(text: str) -> str:
    return " ".join(text.split())


def test_render_writes_an_a4_pdf_next_to_the_draft_without_its_header_or_source_markers(root: Path) -> None:
    draft = write_draft(root)

    code, out, err = run(root, "render", str(draft))

    pdf = draft.with_suffix(".pdf")
    assert (code, err) == (0, "")
    assert out == f"rendered {pdf.name}: 1 page\n"
    pages = pdf_pages(pdf)
    text = flat(" ".join(pages))
    assert "Ran 24/7 on-call, postmortems and operational reviews." in text
    assert "Head of Engineering · Sep 2015 - Apr 2022" in text
    assert "Engineering Leadership - Product Delivery" in text
    assert "src:" not in text and "Application:" not in text and "**" not in text
    assert "Curriculum Vitae | Jane Example | 09/12/2026 | Page 1 of 1" in flat(pages[0])


def test_render_refuses_a_draft_that_fails_the_check(root: Path) -> None:
    draft = write_draft(root, DRAFT_BODY.replace("#### Engineering Manager", "#### CTO"))

    code, out, _ = run(root, "render", str(draft))

    assert code == 1
    assert "line 15: CTO is not in the Parsed CV" in out
    assert not draft.with_suffix(".pdf").exists()


def test_render_refuses_more_than_two_pages_and_names_the_section_that_spills_over(root: Path) -> None:
    long_body = DRAFT_BODY.replace(
        "- Cut production incidents by 30%.\n",
        "".join(f"- Cut production incidents by 30%, story {n}.\n" for n in range(150)),
    )
    draft = write_draft(root, long_body)

    code, out, _ = run(root, "render", str(draft))

    assert code == 3
    assert out.splitlines()[-1] == "over 2 pages: Professional experience runs onto page 3"
    assert not draft.with_suffix(".pdf").exists()
