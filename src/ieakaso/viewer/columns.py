"""The Columns dialog: the table's columns in one strip, in their order on screen, to move left or right."""

from typing import ClassVar

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, HorizontalScroll, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label


class ColumnButton(Button, inherit_bindings=False):
    """One column in the strip. A click chooses it; its keys act on the dialog, and Enter applies instead of pressing."""

    BINDINGS: ClassVar[list] = [
        ("left", "screen.choose(-1)", "Previous column"),
        ("right", "screen.choose(1)", "Next column"),
        ("shift+left", "screen.move(-1)", "Move left"),
        ("shift+right", "screen.move(1)", "Move right"),
        ("enter", "screen.apply", "Apply"),
    ]


class ColumnsScreen(ModalScreen[list[str] | None]):
    """Apply returns the new order; Reset puts the default order back in the strip only; Cancel or Escape changes nothing.

    Only the chosen column can take focus, so Tab leaves the strip in one press, and the column stays marked.
    """

    BINDINGS: ClassVar[list] = [("escape", "cancel", "Cancel")]
    CSS = """
    ColumnsScreen { align: center middle; }
    #columns { width: 100; max-width: 95%; height: auto; border: thick $primary; padding: 1 2; background: $surface; }
    #strip { height: 3; margin-top: 1; }
    #strip Button { width: auto; min-width: 12; margin-right: 1; }
    #strip Button.chosen { background: $accent; text-style: bold; }
    #columns Horizontal { height: auto; margin-top: 1; }
    #columns Horizontal Button { width: auto; min-width: 10; margin-right: 1; }
    """

    def __init__(self, order: list[str], default: list[str]):
        super().__init__()
        self.order = list(order)
        self.default = list(default)
        self.chosen = 0  # index into order

    def compose(self) -> ComposeResult:
        with Vertical(id="columns"):
            yield Label("Columns", classes="title")
            yield Label("Left to right as in the table. Arrows choose a column, Shift+arrows move it, Enter applies.")
            with HorizontalScroll(id="strip"):
                for name in self.order:
                    yield ColumnButton(name, compact=True)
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

    def _show(self) -> None:
        buttons = list(self.query(ColumnButton))
        for index, (button, name) in enumerate(zip(buttons, self.order, strict=True)):
            button.label = name
            button.can_focus = index == self.chosen
            button.set_class(index == self.chosen, "chosen")
        buttons[self.chosen].focus()

    def action_choose(self, step: int) -> None:
        self.chosen = min(max(self.chosen + step, 0), len(self.order) - 1)
        self._show()

    def action_move(self, step: int) -> None:
        target = self.chosen + step
        if not 0 <= target < len(self.order):
            return
        self.order[self.chosen], self.order[target] = self.order[target], self.order[self.chosen]
        self.chosen = target
        self._show()

    @on(Button.Pressed, "#strip Button")
    def _choose_clicked(self, event: Button.Pressed) -> None:
        self.chosen = list(self.query(ColumnButton)).index(event.button)
        self._show()

    @on(Button.Pressed, "#move-left")
    def _move_left(self) -> None:
        self.action_move(-1)

    @on(Button.Pressed, "#move-right")
    def _move_right(self) -> None:
        self.action_move(1)

    @on(Button.Pressed, "#apply")
    def action_apply(self) -> None:
        self.dismiss(list(self.order))

    @on(Button.Pressed, "#reset")
    def _reset(self) -> None:
        name = self.order[self.chosen]
        self.order = list(self.default)
        self.chosen = self.order.index(name)
        self._show()

    @on(Button.Pressed, "#cancel")
    def action_cancel(self) -> None:
        self.dismiss(None)
