"""Textual application + widgets."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Optional

from pymavlink import mavutil
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal
from textual.widgets import DataTable, Header, Label

from .store import MavDataStore
from .transport import ConnectionSettings
from .ui.widgets import FooterWithFPS, MessageDetail, MessageTable, StatusBox


class MavTuiApp(App):
    """Minimal Textual UI that displays incoming MAVLink activity."""

    CSS_PATH = Path(__file__).with_name("styles") / "main.tcss"

    BINDINGS = [("q", "quit", "Quit")]

    def __init__(self, settings: ConnectionSettings, store: Optional[MavDataStore] = None) -> None:
        super().__init__()
        self.title = "MAVLink TUI Monitor"
        self._settings = settings
        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None
        self._store = store or MavDataStore()
        self._last_refresh_time: Optional[float] = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="status-container"):
            yield Label("MAVLink Stage-1 Inspector", id="title")
            yield StatusBox(id="status-box")
        yield MessageTable(id="message-table-container")
        yield MessageDetail(id="message-detail")
        yield FooterWithFPS(id="footer")

    def on_mount(self) -> None:
        self._worker = threading.Thread(
            target=self._mavlink_worker,
            name="mavlink-listener",
            daemon=True,
        )
        self._worker.start()
        self.set_interval(0.1, self._refresh_ui)

    def on_unmount(self) -> None:
        self._stop_event.set()
        if self._worker and self._worker.is_alive():
            self._worker.join(timeout=2)

    def _refresh_ui(self) -> None:
        status_box = self.query_one(StatusBox)
        table_widget = self.query_one(MessageTable)
        detail = self.query_one(MessageDetail)
        snapshot = self._store.snapshot()
        now = time.time()
        fps_value = 0.0
        if self._last_refresh_time is not None:
            delta = now - self._last_refresh_time
            if delta > 0:
                fps_value = 1.0 / delta
        self._last_refresh_time = now
        self.query_one(FooterWithFPS).set_fps(fps_value)

        if snapshot.error:
            status_box.status_text = f"[red]Error:[/red] {snapshot.error}"
            status_box.remove_class("connected")
            status_box.add_class("disconnected")
        else:
            selected_stats = (
                snapshot.messages.get(snapshot.selected_key)
                if snapshot.selected_key
                else None
            )
            selected_id = (
                str(selected_stats.msg_id) if selected_stats and selected_stats.msg_id is not None else "-"
            )
            status_box.status_text = (
                f"Connection: {'OK' if snapshot.connected else 'WAITING'}\n"
                f"Topics: {len(snapshot.messages)}\n"
                f"Selected: {snapshot.selected_key or '-'} (ID {selected_id})"
            )
            if snapshot.connected:
                status_box.add_class("connected")
                status_box.remove_class("disconnected")
            else:
                status_box.remove_class("connected")
                status_box.add_class("disconnected")

        entries = [
            (key, snapshot.messages[key])
            for key in snapshot.ordered_keys
            if key in snapshot.messages
        ]
        table_widget.update_rows(entries, snapshot.selected_key, now)

        if snapshot.selected_key in snapshot.messages:
            payload = snapshot.messages[snapshot.selected_key].last_payload
            detail.clear()
            detail.write(json.dumps(payload, indent=2, default=str))
        else:
            detail.clear()
            detail.write("No message selected.")

    def _mavlink_worker(self) -> None:
        """Background worker that pulls MAVLink packets."""
        connection = None
        while not self._stop_event.is_set():
            try:
                connection = mavutil.mavlink_connection(
                    self._settings.endpoint,
                    **self._settings.make_kwargs(),
                )
                while not self._stop_event.is_set():
                    msg = connection.recv_match(blocking=True, timeout=1)
                    if msg is None:
                        continue
                    msg_type = msg.get_type()
                    if msg_type == "BAD_DATA":
                        continue
                    try:
                        payload = msg.to_dict()
                    except Exception:
                        payload = {"raw": str(msg)}
                    msg_id = msg.get_msgId() if hasattr(msg, "get_msgId") else None
                    self._store.record_message(msg_type, msg_id, payload)
            except Exception as exc:  # pylint: disable=broad-exception-caught
                if self._stop_event.is_set():
                    break
                self._store.record_error(str(exc))
                time.sleep(2)
            finally:
                if connection is not None:
                    try:
                        connection.close()
                    except Exception:
                        pass
                    connection = None

    def _extract_row_key(self, row_key: DataTable.RowKey | str | None) -> Optional[str]:
        if row_key is None:
            return None
        if isinstance(row_key, str):
            return row_key
        return getattr(row_key, "value", None)

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle user selecting a message row."""
        key = self._extract_row_key(event.row_key)
        if key:
            self._store.select(key)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        """Track highlighted row even without explicit select action."""
        key = self._extract_row_key(event.row_key)
        if key:
            self._store.select(key)
