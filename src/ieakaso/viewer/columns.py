"""The Columns dialog: the table's columns in one strip, in their order on screen, to move left or right."""

from typing import ClassVar

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, HorizontalScroll, Vertical
from textual.events import Click
from textual.screen import ModalScreen
from textual.widgets import Button, Label, Static


class ColumnName(Static, can_focus=True):
    """One column in the strip. The focused one is the column the keys and the Move buttons move."""

    def on_click(self, event: Click) -> None:
        self.focus()

    def on_focus(self) -> None:
        self.screen.chosen(self)


class ColumnStrip(HorizontalScroll):
    """The columns left to right: arrows choose one, Shift+arrows move it, Enter applies."""

    BINDINGS: ClassVar[list] = [
        ("left", "choose(-1)", "Previous column"),
        ("right", "choose(1)", "Next column"),
        ("shift+left", "move(-1)", "Move left"),
        ("shift+right", "move(1)", "Move right"),
        ("enter", "apply", "Apply"),
    ]

    def action_choose(self, step: int) -> None:
        self.screen.choose(step)

    def action_move(self, step: int) -> None:
        self.screen.move(step)

    def action_apply(self) -> None:
        self.screen.apply()


class ColumnsScreen(ModalScreen[list[str] | None]):
    """Apply returns the new order; Reset puts the default order back in the strip only; Cancel or Escape changes nothing."""

    BINDINGS: ClassVar[list] = [("escape", "cancel", "Cancel")]
    CSS = """
    ColumnsScreen { align: center middle; }
    #columns { width: 100; max-width: 95%; height: auto; border: thick $primary; padding: 1 2; background: $surface; }
    #strip { height: 3; margin-top: 1; }
    #strip ColumnName { width: auto; height: 1; padding: 0 1; margin-right: 1; background: $panel; }
    #strip ColumnName:focus { background: $accent; color: $text; text-style: bold; }
    #columns Horizontal { height: auto; margin-top: 1; }
    #columns Button { width: auto; min-width: 10; margin-right: 1; }
    """

    def __init__(self, order: list[str], default: list[str]):
        super().__init__()
        self.order = list(order)
        self.default = list(default)
        self.selected = 0

    def compose(self) -> ComposeResult:
        with Vertical(id="columns"):
            yield Label("Columns", classes="title")
            yield Label("Left to right as in the table. Arrows choose a column, Shift+arrows move it, Enter applies.")
            with ColumnStrip(id="strip"):
                for name in self.order:
                    yield ColumnName(name)
            with Horizontal():
                yield Button("Move left", id="move-left", compact=True)
                yield Button("Move right", id="move-right", compact=True)
            with Horizontal():
                yield Button("Apply", id="apply", variant="primary")
                yield Button("Reset to default", id="reset")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        for button_id in ("move-left", "move-right"):
            button = self.query_one(f"#{button_id}", Button)
            button.can_focus = False  # a click keeps the column chosen
            button.active_effect_duration = 0  # otherwise a click within 0.2s of the last one is dropped
        self._show()

    def order_names(self) -> list[str]:
        return list(self.order)

    def _names(self) -> list[ColumnName]:
        return list(self.query(ColumnName))

    def _show(self) -> None:
        names = self._names()
        for widget, name in zip(names, self.order, strict=True):
            widget.update(name)
        names[self.selected].focus()

    def chosen(self, name: ColumnName) -> None:
        self.selected = self._names().index(name)

    def choose(self, step: int) -> None:
        self.selected = min(max(self.selected + step, 0), len(self.order) - 1)
        self._show()

    def move(self, step: int) -> None:
        target = self.selected + step
        if not 0 <= target < len(self.order):
            return
        self.order[self.selected], self.order[target] = self.order[target], self.order[self.selected]
        self.selected = target
        self._show()

    @on(Button.Pressed, "#move-left")
    def _move_left(self) -> None:
        self.move(-1)

    @on(Button.Pressed, "#move-right")
    def _move_right(self) -> None:
        self.move(1)

    @on(Button.Pressed, "#apply")
    def apply(self) -> None:
        self.dismiss(list(self.order))

    @on(Button.Pressed, "#reset")
    def _reset(self) -> None:
        chosen = self.order[self.selected]
        self.order = list(self.default)
        self.selected = self.order.index(chosen)
        self._show()

    @on(Button.Pressed, "#cancel")
    def action_cancel(self) -> None:
        self.dismiss(None)
