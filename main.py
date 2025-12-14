import argparse
import threading
import time
from dataclasses import dataclass
from typing import Optional

from pymavlink import mavutil
from textual.app import App, ComposeResult
from textual.containers import Container
from textual.reactive import reactive
from textual.widgets import Footer, Header, Label, Static


@dataclass(frozen=True)
class StoreSnapshot:
    connected: bool
    heartbeat_count: int
    last_msg: str
    last_timestamp: float
    error: Optional[str]


class MavDataStore:
    """Thread-safe storage for worker-to-UI communication."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._connected = False
        self._heartbeat_count = 0
        self._last_msg = "WAITING..."
        self._last_timestamp = 0.0
        self._error: Optional[str] = None

    def snapshot(self) -> StoreSnapshot:
        with self._lock:
            return StoreSnapshot(
                connected=self._connected,
                heartbeat_count=self._heartbeat_count,
                last_msg=self._last_msg,
                last_timestamp=self._last_timestamp,
                error=self._error,
            )

    def record_message(self, msg_type: str) -> None:
        with self._lock:
            self._connected = True
            self._last_msg = msg_type
            self._last_timestamp = time.time()
            if msg_type == "HEARTBEAT":
                self._heartbeat_count += 1
            self._error = None

    def record_error(self, message: str) -> None:
        with self._lock:
            self._connected = False
            self._error = message


store = MavDataStore()


class StatusBox(Static):
    """Simple widget that shows the latest status text."""

    status_text = reactive("Awaiting data...")

    def watch_status_text(self, value: str) -> None:
        self.update(value)


class MavTuiApp(App):
    """Minimal Textual UI that displays incoming MAVLink activity."""

    CSS = """
    Screen {
        align: center middle;
    }

    #status-container {
        width: 60%;
        height: auto;
        border: round green;
        padding: 2 4;
    }

    #status-box.connected {
        border: solid $success;
        color: $success;
    }

    #status-box.disconnected {
        border: solid $error;
        color: $error;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
    ]

    def __init__(self, connection: str, baudrate: int) -> None:
        super().__init__()
        self._connection = connection
        self._baudrate = baudrate
        self._worker = None
        self._stop_event = threading.Event()

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="status-container"):
            yield Label("MAVLink Stage-0 Monitor", id="title")
            yield StatusBox(id="status-box")
        yield Footer()

    def on_mount(self) -> None:
        self._worker = threading.Thread(
            target=self._mavlink_worker,
            name="mavlink-listener",
            daemon=True,
        )
        self._worker.start()
        self.set_interval(0.1, self._refresh_ui)  # 10 Hz UI refresh

    def on_unmount(self) -> None:
        self._stop_event.set()
        if self._worker and self._worker.is_alive():
            self._worker.join(timeout=2)

    def _refresh_ui(self) -> None:
        status_box = self.query_one(StatusBox)
        snapshot = store.snapshot()

        if snapshot.error:
            status_box.status_text = f"[red]Error:[/red] {snapshot.error}"
            status_box.remove_class("connected")
            status_box.add_class("disconnected")
            return

        delta = time.time() - snapshot.last_timestamp if snapshot.last_timestamp else float("inf")
        status_box.status_text = (
            f"Connection: {'OK' if snapshot.connected else 'WAITING'}\n"
            f"Last Msg: {snapshot.last_msg}\n"
            f"Heartbeats: {snapshot.heartbeat_count}\n"
            f"Last update: {delta:0.1f}s ago"
        )

        if snapshot.connected:
            status_box.add_class("connected")
            status_box.remove_class("disconnected")
        else:
            status_box.remove_class("connected")
            status_box.add_class("disconnected")

    def _mavlink_worker(self) -> None:
        """Background worker that pulls MAVLink packets."""
        connection = None
        while not self._stop_event.is_set():
            try:
                connection = mavutil.mavlink_connection(
                    self._connection,
                    baud=self._baudrate,
                    autoreconnect=True,
                )
                while not self._stop_event.is_set():
                    msg = connection.recv_match(blocking=True, timeout=1)
                    if msg is None:
                        continue
                    store.record_message(msg.get_type())
            except Exception as exc:  # pylint: disable=broad-exception-caught
                if self._stop_event.is_set():
                    break
                store.record_error(str(exc))
                time.sleep(2)
            finally:
                if connection is not None:
                    try:
                        connection.close()
                    except Exception:
                        pass
                    connection = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage-0 MAVLink TUI monitor")
    parser.add_argument(
        "--connection",
        default="/dev/tty.usbmodem01",
        help="pymavlink connection string (serial path or udp:127.0.0.1:14550)",
    )
    parser.add_argument(
        "--baud",
        type=int,
        default=57600,
        help="Baud rate for serial endpoints (ignored for UDP/TCP)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    app = MavTuiApp(connection=args.connection, baudrate=args.baud)
    app.run()


if __name__ == "__main__":
    main()
