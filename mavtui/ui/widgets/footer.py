"""Custom footer with FPS display."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Footer
from textual.widgets._footer import FooterLabel


class FooterWithFPS(Footer):
    """Footer that shows FPS next to the palette key."""

    fps_value = reactive(0.0)

    def __init__(self, *children: Widget, **kwargs) -> None:
        super().__init__(*children, **kwargs)
        self._fps_label = FooterLabel("FPS --.-", classes="footer-fps")

    def compose(self) -> ComposeResult:
        if not self._bindings_ready:
            return
        self._fps_label.update(self._format_fps())
        inserted = False
        for child in super().compose():
            if not inserted and self._is_palette(child):
                yield self._fps_label
                inserted = True
            yield child
        if not inserted:
            yield self._fps_label

    def watch_fps_value(self, value: float) -> None:
        self._fps_label.update(self._format_fps())
        self.refresh(layout=True)

    def set_fps(self, fps: float) -> None:
        self.fps_value = fps

    def _format_fps(self) -> str:
        return f"FPS {self.fps_value:0.1f}"

    @staticmethod
    def _is_palette(widget: Widget) -> bool:
        has_class = getattr(widget, "has_class", None)
        if callable(has_class):
            return widget.has_class("-command-palette")
        classes = getattr(widget, "classes", None)
        if isinstance(classes, str):
            return "-command-palette" in classes.split()
        if isinstance(classes, list):
            return "-command-palette" in classes
        return False
