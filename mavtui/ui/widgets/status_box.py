"""Status box widget."""

from textual.reactive import reactive
from textual.widgets import Static


class StatusBox(Static):
    """Widget that renders connection status text."""

    status_text = reactive("Awaiting data...")

    def watch_status_text(self, value: str) -> None:
        self.update(value)
