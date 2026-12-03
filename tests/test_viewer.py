"""The viewer, driven with Textual's pilot on a fake repo. Never touches the real db/."""

import json
from pathlib import Path

import pytest
from textual.widgets import Button, DataTable, Input, Select, SelectionList, Static
from tracker_fakes import FOLDER, ID, TODAY, cv_version, lead, record, write_db

from ieakaso.tracker import DB_PATH, HIRING_MANAGER, STATUS_LIFECYCLE, VERDICTS
from ieakaso.viewer import ViewerApp
from ieakaso.viewer.columns import ColumnsScreen
from ieakaso.viewer.filters import FILTERS, Filters, FilterScreen
from ieakaso.viewer.screens import CvVersionsScreen, DetailScreen, NoAnswerScreen

SIZE = (200, 60)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "repo"


def db_file(root: Path) -> Path:
    return root / DB_PATH


def stored(root: Path) -> list[dict]:
    return json.loads(db_file(root).read_text())["records"]


def make_app(root: Path, opened: list | None = None, poll: float = 0.05) -> ViewerApp:
    return ViewerApp(
        root, today=lambda: TODAY, opener=(opened.append if opened is not None else None), poll_interval=poll
    )


def rows(app: ViewerApp) -> list[list[str]]:
    table = app.query_one(DataTable)
    return [[str(cell) for cell in table.get_row_at(i)] for i in range(table.row_count)]


def ids(app: ViewerApp) -> list[str]:
    table = app.query_one(DataTable)
    return [table.coordinate_to_cell_key((i, 0)).row_key.value for i in range(table.row_count)]


def hint(app: ViewerApp) -> str:
    return str(app.query_one("#hint", Static).render())


def two_records(root: Path):
    write_db(
        db_file(root),
        lead(id="old", company="Old Co", created_at="2026-09-01"),
        record(id="new", company="New Co", created_at="2026-10-10", applied_on="2026-10-12"),
    )


# the table


async def test_the_table_lists_the_fields_newest_first(root: Path):
    two_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        assert ids(app) == ["new", "old"]
        assert rows(app)[0] == [
            "New Co",
            "Senior Backend Engineer",
            "Applied",
            "1/2 recruiter screening",
            "Apply 84",
            "Berlin, DE",
            "2026-10-10",
            "2026-10-12",
            "",
        ]
        assert rows(app)[1][2:5] == ["Lead", "-", "Apply 84"]
        assert rows(app)[1][7] == ""


async def test_h_hides_and_shows_the_closed_statuses(root: Path):
    write_db(
        db_file(root),
        lead(id="a", created_at="2026-10-01"),
        lead(id="b", created_at="2026-10-02", status="desisted"),
        record(id="c", created_at="2026-10-03", status="not_selected"),
        record(id="d", created_at="2026-10-04", status="offer"),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert len(ids(pilot.app)) == 4
        await pilot.press("h")
        assert ids(pilot.app) == ["d", "a"]
        await pilot.press("h")
        assert len(ids(pilot.app)) == 4


async def test_a_missing_file_shows_an_empty_table_and_a_hint(root: Path):
    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert pilot.app.query_one(DataTable).row_count == 0
        assert "job-analyzer" in hint(pilot.app)
    assert not db_file(root).exists()


async def test_invalid_json_shows_the_error_and_refuses_to_save(root: Path):
    db_file(root).parent.mkdir(parents=True)
    db_file(root).write_text("{ broken")

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        assert "not valid JSON" in hint(app)
        assert app.query_one(DataTable).row_count == 0
        assert app.apply("x", {"notes": "n"}) is False
    assert db_file(root).read_text() == "{ broken"


async def test_the_table_reloads_when_the_file_changes(root: Path):
    write_db(db_file(root), lead())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert len(ids(pilot.app)) == 1
        write_db(db_file(root), lead(), lead(id="b_c_2026-10-11", created_at="2026-10-11"))
        await pilot.pause(0.3)
        assert ids(pilot.app) == ["b_c_2026-10-11", ID]


async def test_a_file_that_appears_is_picked_up(root: Path):
    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        write_db(db_file(root), lead())
        await pilot.pause(0.3)
        assert ids(pilot.app) == [ID]


# sorting


def headers(app: ViewerApp) -> list[str]:
    return [str(column.label) for column in app.query_one(DataTable).ordered_columns]


async def test_every_header_shows_it_can_be_sorted(root: Path):
    two_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert headers(pilot.app) == [
            "Company ↕",
            "Position ↕",
            "Status ↕",
            "Stage ↕",
            "Verdict / score ↕",
            "Location ↕",
            "Analysed ↕",
            "Applied ↕",
            "CV ↕",
        ]


async def click_header(pilot, name: str) -> None:
    table = pilot.app.query_one(DataTable)
    columns = table.ordered_columns
    index = [str(c.label).rsplit(" ", 1)[0] for c in columns].index(name)
    x = sum(c.get_render_width(table) for c in columns[:index]) + 1
    await pilot.click(DataTable, offset=(x, 0))
    await pilot.pause()


def three_companies(root: Path):
    write_db(
        db_file(root),
        lead(id="b", company="beta", created_at="2026-10-01"),
        lead(id="a", company="Alpha", created_at="2026-10-02"),
        lead(id="g", company="Gamma", created_at="2026-10-03"),
    )


async def test_clicking_a_header_cycles_its_sort_and_back_to_newest_first(root: Path):
    three_companies(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert ids(pilot.app) == ["g", "a", "b"]

        await click_header(pilot, "Company")
        assert ids(pilot.app) == ["a", "b", "g"]
        assert headers(pilot.app)[:2] == ["Company ▲", "Position ↕"]

        await click_header(pilot, "Company")
        assert ids(pilot.app) == ["g", "b", "a"]
        assert headers(pilot.app)[0] == "Company ▼"

        await click_header(pilot, "Company")
        assert ids(pilot.app) == ["g", "a", "b"]
        assert headers(pilot.app)[0] == "Company ↕"


async def test_status_sorts_in_lifecycle_order_from_lead(root: Path):
    write_db(
        db_file(root),
        record(id="o", created_at="2026-10-01", status="offer"),
        lead(id="l", created_at="2026-10-02"),
        lead(id="d", created_at="2026-10-03", status="desisted"),
        record(id="n", created_at="2026-10-04", status="no_answer"),
        record(id="s", created_at="2026-10-05", status="not_selected"),
        record(id="a", created_at="2026-10-06"),
        record(id="i", created_at="2026-10-07", status="interviewing"),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await click_header(pilot, "Status")
        assert ids(pilot.app) == ["l", "a", "n", "i", "o", "s", "d"]
        assert headers(pilot.app)[2] == "Status ▲"


def analysis(score: int, verdict: str, on: str = "2026-10-01") -> dict:
    return {"on": on, "doc": "output/x.md", "score": score, "verdict": verdict}


async def test_the_score_sorts_highest_first(root: Path):
    write_db(
        db_file(root),
        lead(id="mid", created_at="2026-10-01", analysis=analysis(84, "Apply")),
        lead(id="top", created_at="2026-10-02", analysis=analysis(92, "Top applicant")),
        lead(id="low", created_at="2026-10-03", analysis=analysis(70, "Stretch")),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await click_header(pilot, "Verdict / score")
        assert ids(pilot.app) == ["top", "mid", "low"]
        assert headers(pilot.app)[4] == "Verdict / score ▼"
        await click_header(pilot, "Verdict / score")
        assert ids(pilot.app) == ["low", "mid", "top"]
        assert headers(pilot.app)[4] == "Verdict / score ▲"
        await click_header(pilot, "Verdict / score")
        assert ids(pilot.app) == ["low", "top", "mid"]
        assert headers(pilot.app)[4] == "Verdict / score ↕"


async def test_dates_sort_newest_first_and_empty_ones_stay_last(root: Path):
    write_db(
        db_file(root),
        lead(id="none", created_at="2026-10-04"),
        record(id="early", created_at="2026-10-01", applied_on="2026-10-02"),
        record(id="late", created_at="2026-10-02", applied_on="2026-10-09"),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await click_header(pilot, "Applied")
        assert ids(pilot.app) == ["late", "early", "none"]
        await click_header(pilot, "Applied")
        assert ids(pilot.app) == ["early", "late", "none"]


async def test_the_analysis_date_sorts_newest_first(root: Path):
    write_db(
        db_file(root),
        lead(id="mid", created_at="2026-10-03", analysis=analysis(84, "Apply", on="2026-10-05")),
        lead(id="new", created_at="2026-10-01", analysis=analysis(84, "Apply", on="2026-10-09")),
        lead(id="old", created_at="2026-10-02", analysis=analysis(84, "Apply", on="2026-10-01")),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await click_header(pilot, "Analysed")
        assert ids(pilot.app) == ["new", "mid", "old"]
        assert headers(pilot.app)[6] == "Analysed ▼"
        await click_header(pilot, "Analysed")
        assert ids(pilot.app) == ["old", "mid", "new"]


async def test_ties_keep_newest_created_first_in_both_directions(root: Path):
    write_db(
        db_file(root),
        lead(id="same_old", company="Same", created_at="2026-10-01"),
        lead(id="other", company="Other", created_at="2026-10-02"),
        lead(id="same_new", company="Same", created_at="2026-10-03"),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await click_header(pilot, "Company")
        assert ids(pilot.app) == ["other", "same_new", "same_old"]
        await click_header(pilot, "Company")
        assert ids(pilot.app) == ["same_new", "same_old", "other"]


async def test_the_stage_sorts_by_number_and_no_stages_stay_last(root: Path):
    write_db(
        db_file(root),
        record(id="second", created_at="2026-10-01", stage=2),
        lead(id="none", created_at="2026-10-02"),
        record(id="first", created_at="2026-10-03", stage=1),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await click_header(pilot, "Stage")
        assert ids(pilot.app) == ["first", "second", "none"]
        await click_header(pilot, "Stage")
        assert ids(pilot.app) == ["second", "first", "none"]


async def test_the_cv_sorts_by_label_and_no_version_stays_last(root: Path):
    with_versions(
        root,
        record(id="en_334", created_at="2026-10-01", cv_version=NEWER),
        lead(id="none", created_at="2026-10-02"),
        record(id="en_333", created_at="2026-10-03", cv_version=MAIN),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await click_header(pilot, "CV")
        assert ids(pilot.app) == ["en_333", "en_334", "none"]
        await click_header(pilot, "CV")
        assert ids(pilot.app) == ["en_334", "en_333", "none"]


async def test_o_steps_the_sort_through_the_columns_and_shift_o_flips_it(root: Path):
    three_companies(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await pilot.press("O")
        assert ids(app) == ["g", "a", "b"]
        assert all(header.endswith("↕") for header in headers(app))

        await pilot.press("o")
        assert ids(app) == ["a", "b", "g"]
        assert headers(app)[0] == "Company ▲"
        await pilot.press("O")
        assert ids(app) == ["g", "b", "a"]
        assert headers(app)[0] == "Company ▼"

        await pilot.press("o")
        assert headers(app)[:2] == ["Company ↕", "Position ▲"]
        await pilot.press(*"ooo")
        assert headers(app)[4] == "Verdict / score ▼"

        await pilot.press(*"oooo")
        assert headers(app)[8] == "CV ▲"
        await pilot.press("o")
        assert ids(app) == ["g", "a", "b"]
        assert all(header.endswith("↕") for header in headers(app))


async def test_the_sort_and_the_cursor_survive_hiding_and_reloading(root: Path):
    closed = lead(id="z", company="Zeta", created_at="2026-10-04", status="desisted")
    write_db(
        db_file(root),
        lead(id="b", company="beta", created_at="2026-10-01"),
        closed,
        lead(id="a", company="Alpha", created_at="2026-10-02"),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        assert app.selected_id() == "z"
        await pilot.press("o")
        assert ids(app) == ["a", "b", "z"]
        assert app.selected_id() == "z"
        await pilot.press("up")
        assert app.selected_id() == "b"

        await pilot.press("h")
        assert ids(app) == ["a", "b"]
        assert app.selected_id() == "b"

        write_db(
            db_file(root),
            lead(id="b", company="beta", created_at="2026-10-01"),
            closed,
            lead(id="a", company="Alpha", created_at="2026-10-02"),
            lead(id="c", company="Casa", created_at="2026-10-05"),
        )
        await pilot.pause(0.3)
        assert ids(app) == ["a", "b", "c"]
        assert headers(app)[0] == "Company ▲"
        assert app.selected_id() == "b"


async def test_position_and_location_sort_alphabetically_and_no_location_stays_last(root: Path):
    write_db(
        db_file(root),
        lead(id="z", created_at="2026-10-01", position="zeta Engineer", location={"city": "Zurich", "country": "CH"}),
        lead(id="n", created_at="2026-10-02", position="Beta Lead", location={"city": None, "country": None}),
        lead(
            id="a", created_at="2026-10-03", position="alpha Manager", location={"city": "amsterdam", "country": "NL"}
        ),
    )

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await click_header(pilot, "Position")
        assert ids(pilot.app) == ["a", "n", "z"]
        await click_header(pilot, "Location")
        assert ids(pilot.app) == ["a", "z", "n"]
        await click_header(pilot, "Location")
        assert ids(pilot.app) == ["z", "a", "n"]


async def test_the_sort_survives_an_edit_in_the_detail_screen(root: Path):
    three_companies(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("o")
        assert ids(pilot.app) == ["a", "b", "g"]
        assert pilot.app.selected_id() == "g"
        await open_detail(pilot)
        await type_into(pilot, "company", "Beaver")
        await pilot.press("escape")
        await pilot.pause()
        assert ids(pilot.app) == ["a", "g", "b"]
        assert headers(pilot.app)[0] == "Company ▲"
        assert pilot.app.selected_id() == "g"


# the detail screen


async def open_detail(pilot) -> DetailScreen:
    await pilot.pause()
    await pilot.press("enter")
    await pilot.pause()
    assert isinstance(pilot.app.screen, DetailScreen)
    return pilot.app.screen


async def wait_for_notification(pilot, text: str, timeout: float = 3.0) -> None:
    """Wait until a notification containing text has been shown.

    A notification is recorded when the app handles its message, after the screen switch a reload may
    cause, so a fixed pause is a race on a slower machine (it failed on the CI runner, never locally).
    """
    seen: list[str] = []
    for _ in range(int(timeout / 0.05)):
        seen += [n.message for n in pilot.app._notifications if n.message not in seen]
        if any(text in m for m in seen):
            return
        await pilot.pause(0.05)
    raise AssertionError(f"no notification with {text!r} within {timeout}s; seen: {seen}")


async def press(pilot, widget_id: str) -> None:
    """Press a button of the current screen (clicking fails for buttons scrolled out of view)."""
    pilot.app.screen.query_one(f"#{widget_id}", Button).press()
    await pilot.pause()
    await pilot.pause()


async def type_into(pilot, widget_id: str, text: str, submit: bool = True) -> None:
    field = pilot.app.screen.query_one(f"#{widget_id}", Input)
    field.value = text
    field.focus()
    await pilot.pause()
    if submit:
        await pilot.press("enter")
    await pilot.pause()


async def test_enter_opens_the_detail_and_escape_goes_back(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        assert pilot.app.screen.query_one("#company", Input).value == "Acme"
        assert pilot.app.screen.query_one("#sal_min", Input).value == "95000"
        await pilot.press("escape")
        await pilot.pause()
        assert not isinstance(pilot.app.screen, DetailScreen)


async def test_an_edit_is_saved_at_once(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        await type_into(pilot, "company", "Acme GmbH")
        await type_into(pilot, "notes", "called them")
        assert stored(root)[0]["company"] == "Acme GmbH"
        assert stored(root)[0]["notes"] == "called them"
        assert rows(pilot.app)[0][0] == "Acme GmbH"


async def test_leaving_a_field_saves_it_too(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        await type_into(pilot, "home_office", "fully remote", submit=False)
        pilot.app.screen.query_one("#position", Input).focus()
        await pilot.pause()
        assert stored(root)[0]["home_office"] == "fully remote"


async def test_an_empty_optional_field_becomes_null(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        await type_into(pilot, "home_office", "")
        await type_into(pilot, "form_url", "")
        await type_into(pilot, "city", "")
        assert stored(root)[0]["home_office"] is None
        assert stored(root)[0]["source"]["form_url"] is None
        assert stored(root)[0]["location"] == {"city": None, "country": "DE"}


async def test_an_invalid_value_is_not_saved_and_the_field_is_restored(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        await type_into(pilot, "applied_on", "next week")
        assert stored(root)[0]["applied_on"] == "2026-10-12"
        assert pilot.app.screen.query_one("#applied_on", Input).value == "2026-10-12"


async def test_the_status_can_be_set_to_any_status(root: Path):
    write_db(db_file(root), lead())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        pilot.app.screen.query_one("#status", Select).value = "applied"
        await pilot.pause()
        await pilot.pause()
        saved = stored(root)[0]
        assert saved["status"] == "applied"
        assert saved["applied_on"] == "2026-10-15"
        assert saved["status_history"][-1] == {"status": "applied", "on": "2026-10-15"}
        assert pilot.app.screen.query_one("#applied_on", Input).value == "2026-10-15"
        pilot.app.screen.query_one("#status", Select).value = "lead"
        await pilot.pause()
        assert stored(root)[0]["status"] == "lead"
        assert len(stored(root)[0]["status_history"]) == 3


async def test_the_current_stage_can_be_chosen(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        pilot.app.screen.query_one("#stage", Select).value = 2
        await pilot.pause()
        assert stored(root)[0]["stage"] == 2


async def test_stages_can_be_added_edited_and_removed(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        await press(pilot, "add_stage")
        assert [s["name"] for s in stored(root)[0]["stages"]] == [
            "recruiter screening",
            "technical interview",
            "New stage",
        ]
        await type_into(pilot, "stage_2_name", "onsite")
        assert stored(root)[0]["stages"][2]["name"] == "onsite"
        await type_into(pilot, "stage_0_description", "45 min")
        assert stored(root)[0]["stages"][0]["description"] == "45 min"
        # removing the current stage (1) moves the current stage back to 0
        await press(pilot, "stage_0_remove")
        assert [s["name"] for s in stored(root)[0]["stages"]] == ["technical interview", "onsite"]
        assert stored(root)[0]["stage"] == 0
        assert isinstance(pilot.app.screen, DetailScreen)


async def test_removing_a_stage_before_the_current_one_keeps_pointing_at_it(root: Path):
    write_db(db_file(root), record(stage=2))

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        await press(pilot, "stage_0_remove")
        assert stored(root)[0]["stage"] == 1
        assert stored(root)[0]["stages"][0]["name"] == "technical interview"


async def test_contacts_can_be_added_edited_and_removed(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        await press(pilot, "add_contact")
        assert len(stored(root)[0]["contacts"]) == 2
        await type_into(pilot, "contact_1_name", "Bob Smith")
        await type_into(pilot, "contact_1_email", "bob@acme.example")
        pilot.app.screen.query_one("#contact_1_type", Select).value = "hiring_manager"
        await pilot.pause()
        assert stored(root)[0]["contacts"][1] == {
            "contact_type": "hiring_manager",
            "name": "Bob Smith",
            "linkedin_url": None,
            "email": "bob@acme.example",
        }
        await press(pilot, "contact_0_remove")
        assert [c["name"] for c in stored(root)[0]["contacts"]] == ["Bob Smith"]


async def test_the_salary_expectation_is_saved_once_complete(root: Path):
    write_db(db_file(root), lead())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        await type_into(pilot, "sal_min", "90000")
        await type_into(pilot, "sal_max", "100000")
        await type_into(pilot, "sal_currency", "eur")
        assert stored(root)[0]["salary_expectation"] is None
        pilot.app.screen.query_one("#sal_period", Select).value = "yearly"
        await pilot.pause()
        assert stored(root)[0]["salary_expectation"] == {
            "period": "yearly",
            "min": 90000,
            "max": 100000,
            "currency": "EUR",
        }


async def test_clearing_the_salary_expectation_makes_it_null(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        for field in ("sal_min", "sal_max", "sal_currency"):
            await type_into(pilot, field, "")
        pilot.app.screen.query_one("#sal_period", Select).clear()
        await pilot.pause()
        assert stored(root)[0]["salary_expectation"] is None


async def test_read_only_fields_have_no_inputs(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        input_ids = {w.id for w in pilot.app.screen.query(Input)}
        assert not input_ids & {
            "id",
            "created_at",
            "analysis",
            "status_history",
            "job_ad",
            "cover_letter",
            "company_research",
            "preps",
            "personal_motivation",
        }
        text = " ".join(str(w.render()) for w in pilot.app.screen.query(Static))
        assert ID in text and "2026-10-10" in text and "Apply, 84/100" in text


async def test_the_detail_shows_the_personal_motivation_read_only(root: Path):
    write_db(db_file(root), record(personal_motivation="I like the mission."))

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        text = " ".join(str(w.render()) for w in pilot.app.screen.query(Static))
        assert "Personal motivation: I like the mission." in text
        assert not any("motivation" in (w.id or "") for w in pilot.app.screen.query(Input))


async def test_the_detail_says_none_yet_without_a_personal_motivation(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        text = " ".join(str(w.render()) for w in pilot.app.screen.query(Static))
        assert "Personal motivation: none yet" in text


# saving: conflicts


async def test_a_conflicting_save_reloads_and_asks_to_redo(root: Path):
    write_db(db_file(root), record())

    async with make_app(root, poll=3600).run_test(size=SIZE) as pilot:  # no watcher: the save itself must notice
        await open_detail(pilot)
        write_db(db_file(root), record(notes="written elsewhere"))
        await type_into(pilot, "company", "Mine")
        assert stored(root)[0]["company"] == "Acme"
        assert stored(root)[0]["notes"] == "written elsewhere"
        assert pilot.app.screen.query_one("#company", Input).value == "Acme"
        assert pilot.app.screen.query_one("#notes", Input).value == "written elsewhere"
        assert any("do your edit again" in n.message for n in pilot.app._notifications)


async def test_an_edit_after_the_watcher_reloaded_keeps_the_other_changes(root: Path):
    write_db(db_file(root), record())

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        write_db(db_file(root), record(notes="written elsewhere"))
        await wait_for_notification(pilot, "changed in another window")
        assert pilot.app.screen.query_one("#notes", Input).value == "written elsewhere"
        await type_into(pilot, "company", "Mine")
        assert stored(root)[0]["company"] == "Mine"
        assert stored(root)[0]["notes"] == "written elsewhere"


# the No answer suggestion


def old_applications(root: Path):
    write_db(
        db_file(root),
        record(id="a", company="A", applied_on="2026-08-01", created_at="2026-08-01"),
        record(id="b", company="B", applied_on="2026-08-02", created_at="2026-08-02"),
        record(id="c", company="C", applied_on="2026-10-10", created_at="2026-10-10"),
    )


async def test_the_launch_dialog_lists_applications_without_an_answer(root: Path):
    old_applications(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert isinstance(pilot.app.screen, NoAnswerScreen)
        assert {s.value for s in pilot.app.screen.query_one(SelectionList).options} == {"a", "b"}
    assert {r["status"] for r in stored(root)} == {"applied"}


async def test_ticked_applications_become_no_answer_and_the_rest_are_suggested_again(root: Path):
    old_applications(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        pilot.app.screen.query_one(SelectionList).select("a")
        await pilot.click("#confirm")
        await pilot.pause()
        by_id = {r["id"]: r for r in stored(root)}
        assert by_id["a"]["status"] == "no_answer"
        assert by_id["a"]["status_history"][-1] == {"status": "no_answer", "on": "2026-10-15"}
        assert by_id["b"]["status"] == "applied" and by_id["c"]["status"] == "applied"

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert isinstance(pilot.app.screen, NoAnswerScreen)
        assert [s.value for s in pilot.app.screen.query_one(SelectionList).options] == ["b"]


async def test_not_now_changes_nothing(root: Path):
    old_applications(root)
    before = db_file(root).read_text()

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.click("#skip")
        await pilot.pause()
        assert not isinstance(pilot.app.screen, NoAnswerScreen)
    assert db_file(root).read_text() == before


async def test_no_dialog_without_candidates(root: Path):
    two_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert not isinstance(pilot.app.screen, NoAnswerScreen)


# opening documents


def with_files(root: Path, *rec: dict) -> None:
    write_db(db_file(root), *rec)
    for item in rec:
        paths = (item["source"]["job_ad"], item["analysis"]["doc"], item["cover_letter"], item["company_research"])
        for rel in (*paths, *(prep["path"] for prep in item["preps"])):
            if rel:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text("x")


async def test_keys_open_the_documents_of_the_selected_application(root: Path):
    with_files(root, record())
    opened: list[Path] = []

    async with make_app(root, opened).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("a", "j", "l", "r", "s")
        await pilot.pause()
    assert [p.name for p in opened] == [
        f"{ID}_job-ad.md",
        f"{ID}_job-analysis.md",
        f"{ID}_cover-letter.md",
        f"{ID}_company-research.md",
        f"{ID}_screening-prep.md",
    ]
    assert all(p.is_relative_to(root) for p in opened)


async def test_the_detail_buttons_open_the_documents(root: Path):
    with_files(root, record())
    opened: list[Path] = []

    async with make_app(root, opened).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        await press(pilot, "open_letter")
        await press(pilot, "open_research")
        await press(pilot, "open_screening")
    assert [p.name for p in opened] == [f"{ID}_cover-letter.md", f"{ID}_company-research.md", f"{ID}_screening-prep.md"]


async def test_m_and_its_button_open_the_hiring_manager_prep(root: Path):
    prep = {"stage": HIRING_MANAGER, "path": f"{FOLDER}/{ID}_hiring-manager-prep.md"}
    with_files(root, record(preps=[*record()["preps"], prep]))
    opened: list[Path] = []

    async with make_app(root, opened).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("m")
        await open_detail(pilot)
        await press(pilot, "open_hiring_manager")
    assert [p.name for p in opened] == [f"{ID}_hiring-manager-prep.md"] * 2


async def test_m_without_a_hiring_manager_prep_opens_nothing(root: Path):
    with_files(root, record())
    opened: list[Path] = []

    async with make_app(root, opened).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("m")
        await pilot.pause()
        messages = [n.message for n in pilot.app._notifications]
    assert opened == []
    assert any("no Hiring-manager prep" in m for m in messages)


async def test_a_missing_document_or_file_opens_nothing(root: Path):
    with_files(root, lead())
    opened: list[Path] = []

    async with make_app(root, opened).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("l", "r", "s")
        (root / lead()["analysis"]["doc"]).unlink()
        await pilot.press("j")
        await pilot.pause()
        messages = [n.message for n in pilot.app._notifications]
    assert opened == []
    assert any("no Cover letter" in m for m in messages)
    assert any("no Company research" in m for m in messages)
    assert any("no Screening prep" in m for m in messages)
    assert any("missing" in m for m in messages)


async def test_the_viewer_never_creates_or_deletes_records(root: Path):
    two_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("n", "d", "delete", "ctrl+n")
        await pilot.pause()
    assert [r["id"] for r in stored(root)] == ["old", "new"]


async def test_the_viewer_backfills_company_research_from_its_repo_when_migrating(root: Path):
    rec = record()
    write_db(db_file(root), {k: v for k, v in rec.items() if k not in ("company_research", "cv_version")}, version=1)
    (root / rec["company_research"]).parent.mkdir(parents=True, exist_ok=True)
    (root / rec["company_research"]).write_text("x")

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert pilot.app.tracker_db.records[0]["company_research"] == rec["company_research"]


# CV versions

MAIN = "cv_2026-10-01"
NEWER = "cv_2026-10-08"
TAILORED = "cv_2026-10-09"


def with_versions(root: Path, *records: dict) -> None:
    write_db(
        db_file(root),
        *records,
        cv_versions=[
            cv_version(),
            cv_version(id=NEWER, label="cv_en_334", captured_at="2026-10-08"),
            cv_version(id=TAILORED, label="cv_for_acme", captured_at="2026-10-09", tailored_for=ID),
        ],
    )


async def test_the_cv_column_shows_the_label_of_the_version_sent(root: Path):
    with_versions(root, record(cv_version=NEWER), lead(id="b_c_2026-10-01", created_at="2026-10-01"))

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        assert headers(pilot.app)[-1] == "CV ↕"
        assert [row[-1] for row in rows(pilot.app)] == ["cv_en_334", ""]


async def test_the_picker_lists_the_versions_with_their_id_and_date(root: Path):
    with_versions(root, record(cv_version=MAIN))

    async with make_app(root).run_test(size=SIZE) as pilot:
        screen = await open_detail(pilot)
        picker = screen.query_one("#cv_version", Select)
        assert picker.value == MAIN
        assert [prompt for prompt, _ in picker._options if _ is not Select.NULL] == [
            "cv_en_333 (cv_2026-10-01, 2026-10-01)",
            "cv_en_334 (cv_2026-10-08, 2026-10-08)",
            "cv_for_acme (cv_2026-10-09, 2026-10-09)",
        ]


async def test_a_tailored_version_is_offered_on_its_own_application_only(root: Path):
    with_versions(root, record(), lead(id="other_job_2026-10-11", created_at="2026-10-11"))

    async with make_app(root).run_test(size=SIZE) as pilot:
        screen = await open_detail(pilot)  # the newest first: other_job
        assert screen.record_id == "other_job_2026-10-11"
        values = [value for _, value in screen.query_one("#cv_version", Select)._options]
        assert TAILORED not in values and MAIN in values


async def test_choosing_a_version_is_saved_at_once(root: Path):
    with_versions(root, record(cv_version=MAIN))

    async with make_app(root).run_test(size=SIZE) as pilot:
        screen = await open_detail(pilot)
        screen.query_one("#cv_version", Select).value = TAILORED
        await pilot.pause()
        await pilot.pause()
        assert stored(root)[0]["cv_version"] == TAILORED
        assert rows(pilot.app)[0][-1] == "cv_for_acme"


async def test_the_picker_can_be_cleared(root: Path):
    with_versions(root, record(cv_version=MAIN))

    async with make_app(root).run_test(size=SIZE) as pilot:
        screen = await open_detail(pilot)
        screen.query_one("#cv_version", Select).value = Select.NULL
        await pilot.pause()
        await pilot.pause()
        assert stored(root)[0]["cv_version"] is None


async def test_setting_applied_in_the_viewer_fills_the_current_version(root: Path):
    with_versions(root, lead())

    async with make_app(root).run_test(size=SIZE) as pilot:
        screen = await open_detail(pilot)
        screen.query_one("#status", Select).value = "applied"
        await pilot.pause()
        await pilot.pause()
        assert stored(root)[0]["cv_version"] == NEWER
        assert pilot.app.screen.query_one("#cv_version", Select).value == NEWER


async def test_v_opens_the_versions_and_a_label_edit_is_saved_at_once(root: Path):
    with_versions(root, record(cv_version=MAIN))

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("v")
        await pilot.pause()
        assert isinstance(pilot.app.screen, CvVersionsScreen)
        await type_into(pilot, f"label_{MAIN}", "Main CV, English")
        data = json.loads(db_file(root).read_text())
        assert data["cv_versions"][0]["label"] == "Main CV, English"
        await pilot.press("escape")
        await pilot.pause()
        assert rows(pilot.app)[0][-1] == "Main CV, English"


async def test_an_empty_label_is_not_saved(root: Path):
    with_versions(root, record(cv_version=MAIN))

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("v")
        await pilot.pause()
        await type_into(pilot, f"label_{MAIN}", "")
        assert json.loads(db_file(root).read_text())["cv_versions"][0]["label"] == "cv_en_333"
        assert pilot.app.screen.query_one(f"#label_{MAIN}", Input).value == "cv_en_333"


async def test_the_personal_motivation_with_brackets_is_shown_literally(root: Path):
    write_db(db_file(root), record(personal_motivation="I want [payments] work [/] and [bold]more[/bold]."))

    async with make_app(root).run_test(size=SIZE) as pilot:
        await open_detail(pilot)
        text = " ".join(str(w.render()) for w in pilot.app.screen.query(Static))
        assert "Personal motivation: I want [payments] work [/] and [bold]more[/bold]." in text


# filters


def located(city, country) -> dict:
    return {"city": city, "country": country}


def staged(stage: int, *names: str) -> dict:
    return {"stage": stage, "stages": [{"name": name, "description": ""} for name in names]}


def test_status_and_verdict_offer_every_value_in_order():
    filters = Filters()
    assert [k for k, _ in filters.choices(FILTERS[0], [])] == list(STATUS_LIFECYCLE)
    assert filters.choices(FILTERS[2], []) == [(v, v) for v in VERDICTS]
    assert filters.choices(FILTERS[0], [])[5] == ("not_selected", "Not selected")


def test_stage_country_and_city_offer_what_the_db_holds_with_the_empty_choice_last():
    records = [
        record(id="a", **staged(1, "Recruiter  screening", "x"), location=located("berlin", "DE")),
        record(id="b", **staged(2, "intro", "recruiter screening"), location=located(None, "AT")),
        lead(id="c", location=located("Amsterdam", None)),
        record(id="d", **staged(1, "Coding test")),
    ]
    filters = Filters()
    stage, country, city = FILTERS[1], FILTERS[3], FILTERS[4]
    assert filters.choices(stage, records) == [
        ("coding test", "Coding test"),
        ("recruiter screening", "Recruiter screening"),
        ("", "Not started"),
    ]
    assert filters.choices(country, records) == [("AT", "AT"), ("DE", "DE"), ("", "(none)")]
    assert filters.choices(city, records) == [
        ("Amsterdam", "Amsterdam"),
        ("berlin", "berlin"),
        ("Berlin", "Berlin"),
        ("", "(none)"),
    ]


def test_ticks_combine_with_or_inside_a_filter_and_and_across_filters():
    filters = Filters()
    applied_apply = record(id="a")
    lead_apply = lead(id="b")
    applied_stretch = record(id="c", analysis={**record()["analysis"], "verdict": "Stretch"})
    filters.set(FILTERS[0], {"lead": "Lead", "applied": "Applied"})
    assert all(filters.keeps(r) for r in (applied_apply, lead_apply, applied_stretch))
    filters.set(FILTERS[2], {"Apply": "Apply"})
    assert [filters.keeps(r) for r in (applied_apply, lead_apply, applied_stretch)] == [True, True, False]
    filters.set(FILTERS[0], {})
    assert not filters.ticked["Status"] and filters.active


def test_a_ticked_value_gone_from_the_db_is_still_offered_ticked():
    filters = Filters()
    filters.set(FILTERS[4], {"Lisbon": "Lisbon"})
    assert filters.choices(FILTERS[4], [record()]) == [("Berlin", "Berlin"), ("Lisbon", "Lisbon")]


def test_the_button_summarises_what_is_ticked():
    filters = Filters()
    assert filters.summary(FILTERS[0]) == "Status: all"
    filters.set(FILTERS[0], {"lead": "Lead", "applied": "Applied"})
    assert filters.summary(FILTERS[0]) == "Status: Lead, Applied"
    filters.set(FILTERS[2], {"Top applicant": "Top applicant", "Apply": "Apply", "Stretch": "Stretch"})
    assert filters.summary(FILTERS[2]) == "Verdict: 3 selected"


def test_h_unticks_the_closed_statuses_and_ticks_them_back():
    filters = Filters()
    assert filters.toggle_closed() is True
    assert set(filters.ticked["Status"]) == {"lead", "applied", "no_answer", "interviewing", "offer"}
    assert filters.toggle_closed() is False
    assert filters.ticked["Status"] == {}

    filters.set(FILTERS[0], {"lead": "Lead", "desisted": "Desisted"})
    assert filters.toggle_closed() is True
    assert filters.ticked["Status"] == {"lead": "Lead"}
    assert filters.toggle_closed() is False
    assert set(filters.ticked["Status"]) == {"lead", "desisted", "not_selected"}


def mixed_records(root: Path):
    write_db(
        db_file(root),
        lead(id="a", company="Alpha", created_at="2026-10-01", location=located("Lisbon", "PT")),
        record(id="b", company="Beta", created_at="2026-10-02"),
        record(
            id="c",
            company="Gamma",
            created_at="2026-10-03",
            status="interviewing",
            analysis={**record()["analysis"], "verdict": "Stretch", "score": 60},
        ),
    )


async def choose(pilot, name: str, *keys: str) -> None:
    await pilot.click(f"#filter-{name}")
    await pilot.pause()
    selection = pilot.app.screen.query_one(SelectionList)
    selection.deselect_all()
    for key in keys:
        selection.select(key)
    await pilot.click("#apply")
    await pilot.pause()


async def test_the_filter_bar_sits_above_the_table_and_starts_with_everything(root: Path):
    mixed_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        buttons = [str(b.label) for b in app.query("#filters Button").results(Button)]
        assert buttons == ["Status: all", "Stage: all", "Verdict: all", "Country: all", "City: all"]
        assert app.query_one("#filters").region.y < app.query_one(DataTable).region.y
        assert len(ids(app)) == 3
        assert hint(app) == ""


async def test_ticking_values_in_the_popup_filters_the_table(root: Path):
    mixed_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await choose(pilot, "status", "lead", "interviewing")
        assert ids(app) == ["c", "a"]
        assert str(app.query_one("#filter-status", Button).label) == "Status: Lead, Interviewing"
        assert hint(app) == "Showing 2 of 3 Applications (filtered). x clears the filters."

        await choose(pilot, "country", "PT")
        assert ids(app) == ["a"]

        await choose(pilot, "verdict", "Stretch")
        assert ids(app) == []
        assert hint(app) == "No Application matches the filters. Press x to clear them."

        await pilot.press("x")
        assert len(ids(app)) == 3
        assert str(app.query_one("#filter-verdict", Button).label) == "Verdict: all"


async def test_cancel_and_escape_leave_the_filter_as_it_was(root: Path):
    mixed_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.click("#filter-status")
        await pilot.pause()
        pilot.app.screen.query_one(SelectionList).select("lead")
        await pilot.click("#cancel")
        await pilot.pause()
        assert len(ids(pilot.app)) == 3
        await pilot.click("#filter-status")
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()
        assert len(ids(pilot.app)) == 3
        assert pilot.app.filters.active is False


async def test_f_focuses_the_filters_arrows_move_and_escape_goes_back(root: Path):
    mixed_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await pilot.press("f")
        assert app.focused.id == "filter-status"
        await pilot.press("left")
        assert app.focused.id == "filter-status"
        await pilot.press("right", "right")
        assert app.focused.id == "filter-verdict"
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, FilterScreen)
        await pilot.press("escape")
        await pilot.pause()
        await pilot.press("escape")
        assert isinstance(app.focused, DataTable)


async def test_h_changes_the_status_filter(root: Path):
    write_db(db_file(root), lead(id="a", created_at="2026-10-01"), lead(id="b", status="desisted"))

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await pilot.press("h")
        assert ids(app) == ["a"]
        status = app.query_one("#filter-status", Button)
        assert str(status.label) == "Status: 5 selected"
        await pilot.pause()
        assert status.region.width >= len("Status: 5 selected")
        assert hint(app) == "Showing 1 of 2 Applications (filtered). x clears the filters."
        await pilot.press("h")
        assert str(app.query_one("#filter-status", Button).label) == "Status: all"


async def test_an_edit_that_leaves_the_filter_takes_the_row_away(root: Path):
    mixed_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await choose(pilot, "status", "lead")
        assert ids(app) == ["a"]
        assert app.apply("a", {"status": "applied"})
        assert ids(app) == []


async def test_filters_survive_a_reload(root: Path):
    mixed_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await choose(pilot, "city", "Lisbon")
        write_db(db_file(root), record(id="b"))
        await pilot.pause(0.3)
        assert ids(app) == []
        assert app.filters.choices(FILTERS[4], app.tracker_db.records) == [("Berlin", "Berlin"), ("Lisbon", "Lisbon")]


# column order


def column_names(app: ViewerApp) -> list[str]:
    return [header.rsplit(" ", 1)[0] for header in headers(app)]


# written out, not imported from the app: the default order is part of the spec
DEFAULT_ORDER = ["Company", "Position", "Status", "Stage", "Verdict / score", "Location", "Analysed", "Applied", "CV"]


async def test_c_opens_the_columns_and_shift_right_moves_one_once_applied(root: Path):
    two_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await pilot.press("c")
        await pilot.pause()
        assert isinstance(app.screen, ColumnsScreen)
        assert app.screen.order == DEFAULT_ORDER

        await pilot.press("shift+right", "shift+right")
        await pilot.pause()
        assert app.screen.order[:3] == ["Position", "Status", "Company"]
        assert column_names(app) == DEFAULT_ORDER  # nothing changes before Apply

        await press(pilot, "apply")
        await pilot.pause()
        assert not isinstance(app.screen, ColumnsScreen)
        assert column_names(app)[:3] == ["Position", "Status", "Company"]
        assert rows(app)[0][2] == "New Co"


async def test_the_move_buttons_move_the_chosen_column(root: Path):
    two_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await pilot.press("c")
        await pilot.pause()
        status = next(b for b in app.screen.query("#strip Button") if str(b.label) == "Status")
        await pilot.click(status)
        await pilot.click("#move-left")
        await pilot.click("#move-left")
        await pilot.click("#move-right")
        await pilot.pause()
        assert app.screen.order[:3] == ["Company", "Status", "Position"]

        await pilot.click("#apply")
        await pilot.pause()
        assert column_names(app)[:3] == ["Company", "Status", "Position"]


async def test_cancel_escape_and_an_unapplied_reset_change_nothing_and_reset_applied_restores_the_default(root: Path):
    two_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await pilot.press("c", "shift+right", "enter")
        await pilot.pause()
        moved = ["Position", "Company", *DEFAULT_ORDER[2:]]
        assert column_names(app) == moved

        await pilot.press("c", "shift+right")
        await press(pilot, "cancel")
        assert column_names(app) == moved
        await pilot.press("c", "shift+right", "escape")
        await pilot.pause()
        assert column_names(app) == moved

        await pilot.press("c")
        await press(pilot, "reset")
        assert app.screen.order == DEFAULT_ORDER
        await pilot.press("escape")
        await pilot.pause()
        assert column_names(app) == moved

        await pilot.press("c")
        await press(pilot, "reset")
        await press(pilot, "apply")
        assert column_names(app) == DEFAULT_ORDER


async def test_the_sort_follows_its_column_after_a_move(root: Path):
    three_companies(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await click_header(pilot, "Company")
        assert ids(app) == ["a", "b", "g"]

        await pilot.press("c", *["shift+right"] * 2, "enter")  # Company goes third
        await pilot.pause()
        assert headers(app)[:3] == ["Position ↕", "Status ↕", "Company ▲"]
        assert ids(app) == ["a", "b", "g"]

        await click_header(pilot, "Company")
        assert ids(app) == ["g", "b", "a"]
        assert headers(app)[2] == "Company ▼"
        await click_header(pilot, "Position")
        assert headers(app)[:3] == ["Position ▲", "Status ↕", "Company ↕"]

        await pilot.press("o")
        assert headers(app)[:3] == ["Position ↕", "Status ▲", "Company ↕"]
        await pilot.press("o")
        assert headers(app)[:3] == ["Position ↕", "Status ↕", "Company ▲"]
        assert ids(app) == ["a", "b", "g"]


async def test_the_selected_application_stays_selected_after_a_move(root: Path):
    three_companies(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await pilot.press("down")
        assert app.selected_id() == "a"

        await pilot.press("c", "shift+right", "enter")
        await pilot.pause()
        assert column_names(app)[0] == "Position"
        assert app.selected_id() == "a"


async def test_c_no_longer_opens_the_cover_letter(root: Path):
    with_files(root, record())
    opened: list[Path] = []

    async with make_app(root, opened).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("c")
        await pilot.pause()
        assert isinstance(pilot.app.screen, ColumnsScreen)
    assert opened == []


async def test_tab_leaves_the_strip_in_one_press_and_the_chosen_column_stays_marked(root: Path):
    two_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        app = pilot.app
        await pilot.press("c", "right", "tab")
        await pilot.pause()
        assert app.screen.focused.id == "apply"
        marked = [str(b.label) for b in app.screen.query("#strip Button") if b.has_class("chosen")]
        assert marked == ["Position"]


async def test_the_columns_open_even_when_the_db_failed_to_load(root: Path):
    db_file(root).parent.mkdir(parents=True)
    db_file(root).write_text("{not json")

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("c", "shift+right", "enter")
        await pilot.pause()
        assert column_names(pilot.app)[:2] == ["Position", "Company"]


async def test_c_does_nothing_over_another_screen(root: Path):
    two_records(root)

    async with make_app(root).run_test(size=SIZE) as pilot:
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(pilot.app.screen, DetailScreen)
        await pilot.press("c")
        await pilot.pause()
        assert isinstance(pilot.app.screen, DetailScreen)
