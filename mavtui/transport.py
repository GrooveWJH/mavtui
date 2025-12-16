"""Connection helpers for MAVLink transports."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_CONNECTION = "udp:127.0.0.1:14550"


@dataclass(frozen=True)
class ConnectionSettings:
    endpoint: str
    is_serial: bool
    baud: int | None = None

    def make_kwargs(self) -> dict:
        kwargs: dict = {"autoreconnect": True}
        if self.is_serial and self.baud:
            kwargs["baud"] = self.baud
        return kwargs


def build_connection_settings(args) -> ConnectionSettings:
    connection = getattr(args, "connection", None) or DEFAULT_CONNECTION
    baud = getattr(args, "baud", 57600)
    return parse_connection_string(connection, baud)


def parse_connection_string(raw: str, cli_baud: int) -> ConnectionSettings:
    """Convert user input into a ConnectionSettings object."""
    value = (raw or DEFAULT_CONNECTION).strip()
    if value.startswith(("udp:", "tcp:")):
        return ConnectionSettings(endpoint=value, is_serial=False)

    target = value
    if value.startswith("serial://"):
        target = value[len("serial://") :]
    elif value.startswith("serial:"):
        target = value[len("serial:") :]

    path, baud = _split_serial_target(target, cli_baud)
    if not path:
        raise ValueError("Serial connection string requires a device path.")
    return ConnectionSettings(endpoint=path, is_serial=True, baud=baud)


def _split_serial_target(target: str, fallback_baud: int) -> tuple[str, int]:
    """Extract device path and baud rate from a serial target."""
    text = target.strip()
    baud = fallback_baud
    if ":" in text:
        maybe_path, maybe_baud = text.rsplit(":", 1)
        maybe_baud = maybe_baud.strip()
        if maybe_baud.isdigit():
            text = maybe_path
            baud = int(maybe_baud)
    return text, baud
