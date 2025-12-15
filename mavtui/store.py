"""Thread-safe storage for MAVLink UI state."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class MessageStats:
    """Frequency + payload snapshot for a message type."""

    name: str
    msg_id: Optional[int] = None
    count: int = 0
    first_timestamp: float = 0.0
    last_timestamp: float = 0.0
    last_payload: Dict = field(default_factory=dict)

    def update(self, payload: Dict, msg_id: Optional[int]) -> None:
        now = time.time()
        self.count += 1
        if self.count == 1:
            self.first_timestamp = now
        self.last_timestamp = now
        self.last_payload = payload
        if msg_id is not None and self.msg_id is None:
            self.msg_id = msg_id

    def hz(self) -> float:
        if self.count <= 1:
            return 0.0
        duration = self.last_timestamp - self.first_timestamp
        if duration <= 0:
            return 0.0
        return (self.count - 1) / duration


@dataclass(frozen=True)
class StoreSnapshot:
    connected: bool
    error: Optional[str]
    messages: Dict[str, MessageStats]
    ordered_keys: List[str]
    selected_key: Optional[str]


class MavDataStore:
    """Shared state between MAVLink worker and Textual UI."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._connected = False
        self._error: Optional[str] = None
        self._messages: Dict[str, MessageStats] = {}
        self._ordered_keys: List[str] = []
        self._selected_key: Optional[str] = None

    def snapshot(self) -> StoreSnapshot:
        with self._lock:
            return StoreSnapshot(
                connected=self._connected,
                error=self._error,
                messages={k: v for k, v in self._messages.items()},
                ordered_keys=list(self._ordered_keys),
                selected_key=self._selected_key,
            )

    def select(self, key: Optional[str]) -> None:
        with self._lock:
            if key is None or key in self._messages:
                self._selected_key = key

    def record_message(self, msg_type: str, msg_id: Optional[int], payload: Dict) -> None:
        with self._lock:
            self._connected = True
            self._error = None
            stats = self._messages.get(msg_type)
            if stats is None:
                stats = MessageStats(name=msg_type, msg_id=msg_id)
                self._messages[msg_type] = stats
                self._ordered_keys.append(msg_type)
                if self._selected_key is None:
                    self._selected_key = msg_type
            stats.update(payload, msg_id)

    def record_error(self, message: str) -> None:
        with self._lock:
            self._connected = False
            self._error = message
