# Drag-and-drop column reordering in the viewer

Research note, 2026-12-03. Question: how easy would it be to let the candidate drag a column of the `viewer` table to change the column order?

Sources: the repo at `7c02bb0`, the installed Textual 8.2.8 source (`.venv/lib/python3.14/site-packages/textual/`, version pinned in `uv.lock:350-363`), Textual's official docs, and the xterm control-sequence spec. No secondary sources.

## Verdict

**Medium effort, and doable.** One correction to the question first: the viewer is not a web page. It is a Textual terminal app (`AGENTS.md`, Viewer bullet; `src/ieakaso/viewer/app.py:11-13`). So the HTML5 Drag and Drop API, pointer events and browser `localStorage` do not apply. Textual's `DataTable` has no column-move API and no column drag-and-drop. A drag has to be built from raw `MouseDown`/`MouseMove`/`MouseUp` events, and it has to stop the header click that already sorts the table. A keyboard way to move columns is cheaper, more reliable in a terminal, and should come first. The drag can sit on top of it.

## 1. How the viewer works today

- **Entry point.** `/ieakaso viewer` only opens a terminal window that runs `uv run ieakaso-view` (`ai/skills/ieakaso/modes/viewer.md:11-25`). The command is `ieakaso.viewer.cli:main`, which calls `ViewerApp(root, opener=...).run()` (`src/ieakaso/viewer/cli.py:26-27`, `:53`).
- **Table widget.** It is a single Textual `DataTable` with `cursor_type="row"` (`app.py:182`). No other table library is used. `textual>=8.2.8` is the only UI dependency (`pyproject.toml:15`).
- **Column definitions.** `COLUMNS` is a module-level tuple of `Column(name, cell, sort_key, starts_descending)` dataclasses (`app.py:79-91`, `:104-131`). There are nine columns in this fixed order: Company, Position, Status, Stage, Verdict / score, Location, Analysed, Applied, CV.
- **How column order is set.** Only by the order of the `COLUMNS` tuple:
  - `on_mount` adds the columns once, as `self.table.add_columns(*self.header_labels())`, with no column keys (`app.py:188`).
  - `header_labels()` lists headers in `COLUMNS` order (`app.py:220-226`).
  - `refresh_table()` clears only the rows (`self.table.clear()`, `app.py:230`; `clear(columns=False)` keeps the columns, `_data_table.py:1582-1605`). It relabels the columns by zipping `table.ordered_columns` with `header_labels()` (`app.py:231-232`), then adds each row's cells in `COLUMNS` order (`app.py:235`).
- **Sorting is tied to column position.** `Sort.column` is "an index into COLUMNS" (`app.py:93-101`). Three places use it:
  - A header click uses `event.column_index`, which is the on-screen index (`app.py:322-331`; `_data_table.py:2681-2687`).
  - `o` walks the columns by index (`app.py:333-336`).
  - Each header's sort arrow is matched by index (`app.py:220-226`).
- **What is saved.** No view state is saved. Sort and filters live only on the app instance (`self.filters = Filters()`, `self.sort = None`, `app.py:172-173`) and are lost on quit. The only thing written is the tracker db, through `write()` → `save()` (`app.py:271-293`). The only file the product keeps outside the repo is `~/.config/ieakaso/repo.toml`, and ADR 0013 limits it to the repo path (`docs/adr/0013-remembered-repo-outside-the-repo.md:3`, `:15`; `src/ieakaso/repo/__init__.py:12-22`).
- **Tests.** `tests/test_viewer.py` asserts the exact header order (`:149-165`). Its `click_header` helper finds a header's x position from `ordered_columns` widths and clicks it with Textual's pilot (`:167-173`).

## 2. What Textual gives you (primary source)

- **No way to reorder columns.**
  - `DataTable` has `add_column`/`add_columns`, `remove_column` and `clear(columns=True)`, but no move, swap or reorder method (`_data_table.py:1611`, `:1738`, `:1832`, `:1582`; `grep move_column|swap_column|reorder` finds nothing).
  - On-screen order is held in the private `_column_locations` `TwoWayDict` (`_data_table.py:751`). `ordered_columns` reads it (`:1990-1998`).
  - The official widget docs list no reorder feature either: https://textual.textualize.io/widgets/data_table/. `sort()` reorders rows only.
- **Header click.** `_on_click` reads `meta["row"] == -1` and posts `HeaderSelected(column_key, column_index, label)`, where `column_index` is the on-screen index (`_data_table.py:2669-2687`, message class `:623-647`). Each cell's style carries `{"row", "column"}` meta (`:2136`). That lets a mouse event tell which header it is over via `event.style.meta`, as `_on_mouse_move` already does (`:2555-2571`).
- **Mouse events.** `MouseDown`, `MouseMove` and `MouseUp` exist and carry `button` and `style` (`events.py:331-380`, `:572-597`). The docs say "When the button is initially pressed, Textual sends a MouseDown event, followed by MouseUp when the button is released", and that a widget gets `MouseMove` while the pointer is over it (https://textual.textualize.io/guide/input/#click-events, https://textual.textualize.io/guide/input/#mouse-movements).
- **Mouse capture.** `Widget.capture_mouse()` sends all mouse events to one widget wherever the pointer is (`widget.py:4614-4630`; https://textual.textualize.io/guide/input/#mouse-capture). A drag needs this so the release is not lost when the pointer leaves the table.
- **The click-after-drag trap.** The app creates a `Click` whenever `MouseUp` lands on the same widget as `MouseDown`, and it builds that `Click` from the `MouseUp` event (`app.py:4083-4116`). A drag from one header to another stays inside the same `DataTable`, so it still produces a `Click`. That click sorts by the column under the release point (`app.py:322-331`). A drag implementation has to swallow that click.
- **Terminal support.** On Linux/macOS, Textual turns on xterm modes 1000, 1003 and 1006 (`drivers/linux_driver.py:128-139`). The xterm spec defines 1003 as any-event tracking: "all motion events are reported, even if no mouse button is down". Motion is reported only when the pointer reaches a new character cell (https://invisible-island.net/xterm/ctlseqs/ctlseqs.html, "Mouse Tracking"). So drag motion arrives in whole cells. That is enough for dropping on column boundaries, but there is no smooth ghost image.
- **Testing.** `Pilot` has `mouse_down`, `mouse_up`, `hover` and `click` (`pilot.py:100`, `:147`, `:192`, `:349`), so a drag can be tested the same way `click_header` tests clicks today.

## 3. What it would take

### 3a. Make the column order a value, not the tuple order (needed by any approach)

1. Give each `Column` a stable key, for example `key="company"`. Add the table's columns with those keys (`add_column(label, key=...)`, `_data_table.py:1611-1636`).
2. Add `self.column_order: tuple[str, ...]` to `ViewerApp`, defaulting to the `COLUMNS` order. Use it in `header_labels()`, the cell order in `refresh_table()`, and the relabel loop. To apply a new order, call `self.table.clear(columns=True)` and add the columns again in the new order. `refresh_table` already rebuilds every row, so this costs little. This also drops the need to touch the private `_column_locations`.
3. Change `Sort.column` from a `COLUMNS` index to a column key. Map `HeaderSelected.column_key` (instead of `column_index`) to it. Make `o` step through `column_order` instead of `range(len(COLUMNS))` (`app.py:93-101`, `:322-340`).

### 3b. Keyboard reordering (recommended first; also the accessible path)

- The table is a row cursor (`app.py:182`), so there is no focused column. The natural thing to move is the sorted column. Example bindings, following the `o`/`O` style (`app.py:147-148`): `<` and `>` move the sorted column one place left or right. With no sort active they do nothing and show a notify.
- If you would rather not tie it to sorting, a small modal works too. It would list the columns in a `ListView`/`SelectionList` with move-up and move-down keys, in the same style as the existing `FilterScreen`/`CvVersionsScreen` modals (`filters.py:142-175`, `screens.py:82-135`). It could also hold a "Reset column order" action.

### 3c. Mouse drag (optional, on top of 3b)

- Subclass `DataTable` (for example `ApplicationsTable`) and replace the widget at `app.py:182`:
  - **`_on_mouse_down`:** if `event.style.meta.get("row") == -1`, remember the source column, but don't start a drag yet.
  - **`_on_mouse_move`:** once the pointer has moved at least one cell with button 1 held, start the drag. Call `capture_mouse()` and show a drop marker, for example by styling the target header or updating `#hint` to "Moving Status → before Location".
  - **`_on_mouse_up`:** release the mouse and read the target column from `event.style.meta["column"]`. Post a custom `ColumnMoved(key, new_index)` message for `ViewerApp` to apply, and set a flag so the `Click` that follows does nothing.
  - **`_on_click`:** if the flag is set, clear it and return without calling super. Otherwise call super, so header-click sorting is unchanged.
- Escape during a drag cancels it.

### 3d. Where the chosen order would be saved

| Option | Fits? | Why |
|---|---|---|
| Not saved (session only, like sort and filters today) | Best first step | Matches `app.py:172-173`. No new files, no ADR. |
| `db/ieakaso_db.json` | No | That file is the applications tracker. A new top-level key changes the schema, so it would need a `SCHEMA_VERSION` bump, a `_migrate` step and a `docs/database.md` entry (`AGENTS.md`, Tracker bullet). It would also put a UI preference in candidate data and make every reorder a db write that the poller sees as a reload (`app.py:201-205`). |
| `config.yml` | No | It holds the candidate's data (`AGENTS.md`, User data) and the viewer doesn't read it today. |
| `~/.config/ieakaso/viewer.toml` | Possible, with an ADR | It is per-user and survives a repo clean. But ADR 0013 makes `repo.toml` "the first file the product writes outside the repo" and keeps it to a path. A second file there is a decision that needs its own ADR. Tests must pass the config dir in (`cli.py:34`, `:49`). |
| `db/viewer.json` (gitignored, in the repo) | Possible | It sits beside the other user files. The AGENTS.md rule applies: add it to `.gitignore` and to the cleaner's `USER_FILES` (`src/ieakaso/devtools/cleaner.py:26`) together, or `tests/test_cleaner_drift.py` fails. |

Recommendation: ship it session-only. If the candidate wants it to survive a restart, save it to the config folder next to `repo.toml` and record that in a short ADR. It is a view preference, not candidate data. In either case the code must ignore unknown keys and add any missing ones, so a column added later still appears.

### 3e. Touch and mobile

- Not relevant in the usual sense. The viewer runs in a desktop terminal. A touch drag depends on whether the terminal app turns touch into mouse-tracking reports, and that is outside both Ieakaso and Textual. Ieakaso has no web or mobile front end.
- Because motion arrives in whole cells (xterm spec above), narrow columns are small drop targets. That is one more reason to offer the keyboard path.

## 4. Effort and files touched

- **Keyboard reordering plus key-based sort, session only: small to medium.** About 60-100 lines in `src/ieakaso/viewer/app.py`, plus tests.
- **Plus mouse drag: medium.** Add a `DataTable` subclass (~60-80 lines, in `app.py` or a new `src/ieakaso/viewer/table.py`) and pilot drag tests.
- **Plus saving the order: small extra, plus an ADR.**

Files:

- `src/ieakaso/viewer/app.py`: column keys, `column_order`, key-based `Sort`, `header_labels`/`refresh_table`, new bindings, the `ColumnMoved` handler.
- `src/ieakaso/viewer/table.py` (new, drag only): the `DataTable` subclass.
- `tests/test_viewer.py`: header-order tests, move tests, the sort arrow following a moved column, `o` stepping in display order, drag-does-not-sort, cancel.
- `ai/skills/ieakaso/modes/viewer.md:39` and `README.md:173`: the key lists the candidate is told.
- If saved: `src/ieakaso/repo/__init__.py` or a new viewer prefs module, a new `docs/adr/0016-*.md`, and, for the in-repo option, `.gitignore` and `src/ieakaso/devtools/cleaner.py`.

Per the repo's workflow (memory: issue before implementation), the agreed spec should be filed as a GitHub issue before coding.

## 5. Risks

- **Sort/drag conflict.** Without the click-swallowing flag, every drag also sorts or un-sorts the table (`app.py:4083-4116` in Textual; `app.py:322-331` in the viewer).
- **Index-based sort breaks.** If only the display order changes and `Sort.column` stays a `COLUMNS` index, header clicks sort the wrong column. Change it to a key (3a).
- **Private API temptation.** Reordering by writing to `DataTable._column_locations` would work, but it is private and could break on a Textual upgrade. Prefer `clear(columns=True)` and adding the columns again.
- **Test brittleness.** `click_header` (`tests/test_viewer.py:167-173`) works out positions from column widths, and drag tests will too. Keep them key-based.
- **Terminal variance.** Some terminals, multiplexers (tmux without `mouse on`) or SSH sessions drop motion reports, so the drag silently does nothing. The keyboard path covers that case.
- **Saved order going stale.** A saved order must survive columns being added or renamed in later versions (3d).
