"""The viewer's main screen: the table of Applications, and every write to the db."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import ClassVar

from rich.text import Text
from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Button, DataTable, Footer, Header, Static

from ieakaso.tracker import (
    DB_PATH,
    HIRING_MANAGER,
    RECRUITER_SCREENING,
    STATUS_LIFECYCLE,
    ConflictError,
    Db,
    InvalidRecordError,
    TrackerError,
    load,
    no_answer_suggestions,
    prep_of,
    save,
    set_cv_version_label,
    set_status,
    update_record,
)
from ieakaso.viewer.columns import ColumnsScreen
from ieakaso.viewer.filters import FILTERS, Filter, FilterBar, Filters, FilterScreen
from ieakaso.viewer.screens import CvVersionsScreen, DetailScreen, NoAnswerScreen, label

STATUS_STYLES = {
    "lead": "cyan",
    "desisted": "dim",
    "applied": "blue",
    "no_answer": "yellow",
    "interviewing": "magenta",
    "offer": "bold green",
    "not_selected": "red",
}
VERDICT_STYLES = {"Top applicant": "bold green", "Apply": "green", "Stretch": "yellow", "Don't apply": "red"}


def prep_path(record: dict, stage: str) -> str | None:
    return (prep_of(record, stage) or {}).get("path")


DOCUMENTS = {  # key -> (what the candidate sees, where the path is in the record)
    "ad": ("Job ad", lambda record: record["source"]["job_ad"]),
    "analysis": ("Job analysis", lambda record: record["analysis"]["doc"]),
    "letter": ("Cover letter", lambda record: record["cover_letter"]),
    "research": ("Company research", lambda record: record["company_research"]),
    "screening": ("Screening prep", lambda record: prep_path(record, RECRUITER_SCREENING)),
    "hiring_manager": ("Hiring-manager prep", lambda record: prep_path(record, HIRING_MANAGER)),
}
UNSORTED, ASCENDING, DESCENDING = "↕", "▲", "▼"
NO_FILE_HINT = "No Applications yet. Run `/ieakaso job-analyzer <job ad>` in your coding assistant to track one."


def filter_id(flt: Filter) -> str:
    return f"filter-{flt.name.casefold()}"


def location_label(record: dict) -> str:
    return ", ".join(part for part in (record["location"]["city"], record["location"]["country"]) if part)


def stage_label(record: dict) -> str:
    stages = record["stages"]
    stage = f"{record['stage']}/{len(stages)}" if stages else "-"
    if 0 < record["stage"] <= len(stages):
        stage += f" {stages[record['stage'] - 1]['name']}"
    return stage


@dataclass(frozen=True)
class Column:
    """One column of the table: its header, what its cell shows, and how it sorts.

    `sort_key` returns None for an empty value, which always sorts last. `starts_descending` is the
    direction of the first sort: best score and newest date first.
    """

    name: str
    cell: Callable[[ViewerApp, dict], Text | str]
    sort_key: Callable[[ViewerApp, dict], object]
    starts_descending: bool = False


@dataclass(frozen=True)
class Sort:
    column: str  # the name of a column in COLUMNS
    descending: bool

    @classmethod
    def first(cls, column: str) -> Sort:
        """A column sorted in its first direction."""
        return cls(column, COLUMN_BY_NAME[column].starts_descending)


COLUMNS = (
    Column("Company", lambda app, r: r["company"], lambda app, r: r["company"].casefold()),
    Column("Position", lambda app, r: r["position"], lambda app, r: r["position"].casefold()),
    Column(
        "Status",
        lambda app, r: Text(label(r["status"]), style=STATUS_STYLES[r["status"]]),
        lambda app, r: STATUS_LIFECYCLE.index(r["status"]),
    ),
    Column("Stage", lambda app, r: stage_label(r), lambda app, r: r["stage"] if r["stages"] else None),
    Column(
        "Verdict / score",
        lambda app, r: Text(
            f"{r['analysis']['verdict']} {r['analysis']['score']}", style=VERDICT_STYLES[r["analysis"]["verdict"]]
        ),
        lambda app, r: r["analysis"]["score"],
        starts_descending=True,
    ),
    Column("Location", lambda app, r: location_label(r), lambda app, r: location_label(r).casefold() or None),
    Column("Analysed", lambda app, r: r["analysis"]["on"], lambda app, r: r["analysis"]["on"], starts_descending=True),
    Column(
        "Applied", lambda app, r: r["applied_on"] or "", lambda app, r: r["applied_on"] or None, starts_descending=True
    ),
    Column(
        "CV",
        lambda app, r: app.cv_label(r["cv_version"]),
        lambda app, r: app.cv_label(r["cv_version"]).casefold() or None,
    ),
)


COLUMN_BY_NAME = {column.name: column for column in COLUMNS}
DEFAULT_ORDER = tuple(COLUMN_BY_NAME)


class ViewerApp(App):
    TITLE = "Ieakaso: Applications"
    CSS = """
    #hint { padding: 0 1; height: auto; }
    #hint.error { color: $error; text-style: bold; }
    #hint.empty { display: none; }
    #filters { height: auto; padding: 0 1; }
    #filters Button { width: auto; min-width: 12; margin-right: 1; }
    """
    BINDINGS: ClassVar[list] = [
        Binding("f", "focus_filters", "Filters"),
        Binding("x", "clear_filters", "Clear filters"),
        Binding("h", "toggle_closed", "Hide/show closed"),
        Binding("o", "sort_next", "Sort"),
        Binding("O", "flip_sort", "Flip sort", show=False),
        Binding("a", "open_document('ad')", "Job ad"),
        Binding("j", "open_document('analysis')", "Job analysis"),
        Binding("l", "open_document('letter')", "Cover letter"),
        Binding("r", "open_document('research')", "Company research"),
        Binding("s", "open_document('screening')", "Screening prep"),
        Binding("m", "open_document('hiring_manager')", "Hiring-manager prep"),
        Binding("v", "cv_versions", "CV versions"),
        Binding("c", "columns", "Columns"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(
        self,
        root: Path,
        *,
        today: Callable[[], date] = date.today,
        opener: Callable[[Path], None] | None = None,
        poll_interval: float = 1.0,
    ):
        super().__init__()
        self.root = root
        self.today = today
        self.opener = opener or (lambda path: None)
        self.poll_interval = poll_interval
        self.filters = Filters()
        self.sort: Sort | None = None  # None: newest created first
        self.column_order: list[str] = list(DEFAULT_ORDER)  # names of COLUMNS, left to right on screen
        self.tracker_db: Db = Db(root / DB_PATH)

    def compose(self) -> ComposeResult:
        yield Header()
        with FilterBar(id="filters"):
            for flt in FILTERS:
                yield Button(self.filters.summary(flt), id=filter_id(flt), compact=True)
        yield Static("", id="hint")
        yield DataTable(id="applications", cursor_type="row", zebra_stripes=True)
        yield Footer()

    def on_mount(self) -> None:
        self.table = self.query_one("#applications", DataTable)
        self.hint = self.query_one("#hint", Static)
        self.table.add_columns(*self.header_labels())
        self.reload()
        self.set_interval(self.poll_interval, self._poll)
        found = no_answer_suggestions(self.tracker_db, self.today()) if not self.tracker_db.error else []
        if found:
            self.push_screen(NoAnswerScreen(found), self._mark_no_answer)

    # reading

    def reload(self) -> None:
        self.tracker_db = load(self.root / DB_PATH, root=self.root)
        self.refresh_table()

    def _poll(self) -> None:
        if not self.tracker_db.changed_on_disk():
            return
        self.reload()
        self.notify("db/ieakaso_db.json changed on disk; reloaded.")
        for screen in self.screen_stack:
            if isinstance(screen, DetailScreen):
                screen.db_reloaded()

    def visible_records(self) -> list[dict]:
        records = sorted(self.tracker_db.records, key=lambda r: (r["created_at"], r["id"]), reverse=True)
        records = [r for r in records if self.filters.keeps(r)]
        if self.sort is None:
            return records
        keys = {r["id"]: COLUMN_BY_NAME[self.sort.column].sort_key(self, r) for r in records}
        present = [r for r in records if keys[r["id"]] is not None]
        empty = [r for r in records if keys[r["id"]] is None]
        return sorted(present, key=lambda r: keys[r["id"]], reverse=self.sort.descending) + empty

    def header_labels(self) -> list[str]:
        def icon(name: str) -> str:
            if self.sort is None or self.sort.column != name:
                return UNSORTED
            return DESCENDING if self.sort.descending else ASCENDING

        return [f"{name} {icon(name)}" for name in self.column_order]

    def shown_columns(self) -> list[Column]:
        return [COLUMN_BY_NAME[name] for name in self.column_order]

    def refresh_table(self, *, reorder: bool = False) -> None:
        """Fill the table again; with reorder, add its columns again too, in column_order."""
        selected = self.selected_id()
        self.table.clear(columns=reorder)
        if reorder:
            self.table.add_columns(*self.header_labels())
        for column, header in zip(self.table.ordered_columns, self.header_labels(), strict=True):
            column.label = Text(header)
        records = self.visible_records()
        for record in records:
            self.table.add_row(*(column.cell(self, record) for column in self.shown_columns()), key=record["id"])
        if selected in {r["id"] for r in records}:
            self.table.move_cursor(row=self.table.get_row_index(selected))
        for flt in FILTERS:
            button = self.query_one(f"#{filter_id(flt)}", Button)
            button.label = self.filters.summary(flt)
            button.refresh(layout=True)  # its width follows the label
        self._set_hint(len(records))

    def cv_label(self, version_id: str | None) -> str:
        """The label of a CV version, or nothing for an Application without one."""
        version = self.tracker_db.find_cv_version(version_id) if version_id else None
        return version["label"] if version else ""

    def _set_hint(self, shown: int) -> None:
        db = self.tracker_db
        if db.error:
            text, kind = f"{db.error}\nNothing can be saved until the file is fixed or removed.", "error"
        elif not db.records:
            text, kind = NO_FILE_HINT, ""
        elif not shown:
            text, kind = "No Application matches the filters. Press x to clear them.", ""
        elif self.filters.active:
            text, kind = f"Showing {shown} of {len(db.records)} Applications (filtered). x clears the filters.", ""
        else:
            text, kind = "", "empty"
        self.hint.update(text)
        self.hint.set_classes(kind)

    def selected_id(self) -> str | None:
        if not self.table.row_count:
            return None
        return self.table.coordinate_to_cell_key(self.table.cursor_coordinate).row_key.value

    # writing: every change goes through the tracker

    def write(self, operation: Callable[[Db], object]) -> bool:
        """Run a tracker operation on the db and save it at once. False when nothing was saved."""
        try:
            operation(self.tracker_db)
            save(self.tracker_db)
        except InvalidRecordError as error:
            self.notify(str(error), title="Not saved", severity="error", timeout=8)
            return False
        except ConflictError:
            self.reload()
            self.notify(
                "The file changed on disk since it was read. It was reloaded; please do your edit again.",
                title="Not saved",
                severity="warning",
                timeout=8,
            )
            return False
        except TrackerError as error:
            self.reload()
            self.notify(str(error), title="Not saved", severity="error", timeout=8)
            return False
        self.refresh_table()
        return True

    def apply(self, record_id: str, changes: dict) -> bool:
        return self.write(lambda db: update_record(db, record_id, changes, self.today()))

    def set_label(self, version_id: str, new_label: str) -> bool:
        return self.write(lambda db: set_cv_version_label(db, version_id, new_label))

    def _mark_no_answer(self, ids: list[str] | None) -> None:
        if not ids:
            return

        def mark(db: Db) -> None:
            for record_id in ids:
                set_status(db, record_id, "no_answer", self.today())

        if self.write(mark):
            self.notify(f"{len(ids)} Application(s) set to No answer.")

    # actions

    @on(DataTable.RowSelected)
    def _open_detail(self, event: DataTable.RowSelected) -> None:
        self.push_screen(DetailScreen(event.row_key.value))

    def sort_by(self, sort: Sort | None) -> None:
        self.sort = sort
        self.refresh_table()

    @on(DataTable.HeaderSelected)
    def _sort_by_header(self, event: DataTable.HeaderSelected) -> None:
        """A header click goes through its column's first direction, the other one, and back to newest first."""
        first = Sort.first(self.column_order[event.column_index])
        if self.sort is None or self.sort.column != first.column:
            self.sort_by(first)
        elif self.sort == first:
            self.sort_by(Sort(first.column, not first.descending))
        else:
            self.sort_by(None)

    def action_sort_next(self) -> None:
        """Sort by the next column to the right on screen; after the last one, back to newest first."""
        following = 0 if self.sort is None else self.column_order.index(self.sort.column) + 1
        self.sort_by(Sort.first(self.column_order[following]) if following < len(self.column_order) else None)

    def action_flip_sort(self) -> None:
        if self.sort is not None:
            self.sort_by(Sort(self.sort.column, not self.sort.descending))

    def action_cv_versions(self) -> None:
        if len(self.screen_stack) == 1 and not self.tracker_db.error:
            self.push_screen(CvVersionsScreen())

    def action_columns(self) -> None:
        if len(self.screen_stack) == 1:
            self.push_screen(ColumnsScreen(self.column_order, list(DEFAULT_ORDER)), self._columns_chosen)

    def _columns_chosen(self, order: list[str] | None) -> None:
        if order is not None:
            self.column_order = order
            self.refresh_table(reorder=True)

    def action_toggle_closed(self) -> None:
        hidden = self.filters.toggle_closed()
        self.refresh_table()
        self.notify("Hiding Desisted and Not selected." if hidden else "Showing Desisted and Not selected.")

    # filters

    @on(Button.Pressed, "#filters Button")
    def _open_filter(self, event: Button.Pressed) -> None:
        flt = next(f for f in FILTERS if filter_id(f) == event.button.id)
        choices = self.filters.choices(flt, self.tracker_db.records)
        self.push_screen(FilterScreen(flt.name, choices, self.filters.ticked[flt.name]), self._filter_chosen(flt))

    def _filter_chosen(self, flt: Filter) -> Callable[[dict[str, str] | None], None]:
        def chosen(ticked: dict[str, str] | None) -> None:
            if ticked is not None:
                self.filters.set(flt, ticked)
                self.refresh_table()

        return chosen

    def action_focus_filters(self) -> None:
        if len(self.screen_stack) == 1:
            self.query_one(f"#{filter_id(FILTERS[0])}", Button).focus()

    def action_clear_filters(self) -> None:
        if self.filters.active:
            self.filters.clear()
            self.refresh_table()
            self.notify("Filters cleared.")

    def action_open_document(self, kind: str) -> None:
        screen = self.screen
        record_id = screen.record_id if isinstance(screen, DetailScreen) else self.selected_id()
        record = self.tracker_db.find(record_id) if record_id else None
        if record is None:
            return
        label, path_of = DOCUMENTS[kind]
        relative = path_of(record)
        if not relative:
            self.notify(f"This Application has no {label} yet.", severity="warning")
        elif not (self.root / relative).is_file():
            self.notify(f"The {label} file is missing: {relative}", severity="error")
        else:
            self.opener(self.root / relative)
