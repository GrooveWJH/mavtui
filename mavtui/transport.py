"""Connection helpers for MAVLink transports."""

from __future__ import annotations

from dataclasses import dataclass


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
    if getattr(args, "transport", "serial") == "udp":
        endpoint = args.udp_endpoint or f"udp:{args.udp_host}:{args.udp_port}"
        if not endpoint.startswith("udp:"):
            endpoint = f"udp:{endpoint}"
        return ConnectionSettings(endpoint=endpoint, is_serial=False)

    serial_path = args.connection or args.serial_path
    return ConnectionSettings(endpoint=serial_path, is_serial=True, baud=args.baud)
