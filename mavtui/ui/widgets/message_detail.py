"""Message detail pane."""

from textual.widgets import Log


class MessageDetail(Log):
    """Displays the payload for the selected message."""

    def on_mount(self) -> None:  # type: ignore[override]
        self.highlight = True
        self.wrap = False
