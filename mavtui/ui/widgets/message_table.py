"""Data table widget for displaying MAVLink topics."""

from __future__ import annotations

import time
from typing import Iterable, Optional, Tuple

from textual.app import ComposeResult
from textual.containers import Container
from textual.widgets import DataTable

from ...store import MessageStats


class MessageTable(Container):
    """Thin wrapper around a DataTable with stable updates."""

    def __init__(self, *, id: Optional[str] = None) -> None:
        super().__init__(id=id or "message-table-box")
        self._table = DataTable(id="message-table")
        self._row_keys: set[str] = set()

    def compose(self) -> ComposeResult:
        yield self._table

    def on_mount(self) -> None:  # type: ignore[override]
        table = self._table
        table.add_column("Msg", key="msg")
        table.add_column("ID", key="msg_id")
        table.add_column("Hz", key="hz")
        table.add_column("Count", key="count")
        table.add_column("Last", key="last")
        table.cursor_type = "row"
        table.zebra_stripes = True

    @property
    def data_table(self) -> DataTable:
        return self._table

    def update_rows(
        self,
        entries: Iterable[Tuple[str, MessageStats]],
        selected_key: Optional[str],
        now: float,
    ) -> None:
        table = self._table
        seen: set[str] = set()
        hz_map: dict[str, float] = {}

        for name, stats in entries:
            hz_value = stats.hz()
            age = now - stats.last_timestamp if stats.last_timestamp else float("inf")
            msg_id_text = str(stats.msg_id) if stats.msg_id is not None else "-"
            hz_map[name] = hz_value
            seen.add(name)

            if name in self._row_keys:
                table.update_cell(name, "msg_id", msg_id_text)
                table.update_cell(name, "hz", f"{hz_value:0.1f}")
                table.update_cell(name, "count", str(stats.count))
                table.update_cell(name, "last", f"{age:0.1f}s")
            else:
                table.add_row(
                    name,
                    msg_id_text,
                    f"{hz_value:0.1f}",
                    str(stats.count),
                    f"{age:0.1f}s",
                    key=name,
                )
                self._row_keys.add(name)

        for stale in list(self._row_keys - seen):
            table.remove_row(stale)
            self._row_keys.remove(stale)

        if hz_map:
            hz_min = min(hz_map.values())
            hz_max = max(hz_map.values())
            span = hz_max - hz_min if hz_max != hz_min else 1.0
            for row_key, hz_value in hz_map.items():
                norm = (hz_value - hz_min) / span if span else 0.0
                norm = max(0.0, min(1.0, norm))
                g = int(255 * (1 - norm))
                b = int(255 * (1 - norm))
                color = f"[rgb(255,{g},{b})]"
                table.update_cell(row_key, "hz", f"{color}{hz_value:0.1f}[/]")

        if selected_key in self._row_keys:
            try:
                row_index = table.get_row_index(selected_key)
                if table.is_valid_row_index(row_index):
                    table.cursor_coordinate = (row_index, 0)
            except Exception:
                pass
