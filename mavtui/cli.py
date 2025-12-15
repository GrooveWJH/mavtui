"""Command-line helpers."""

from __future__ import annotations

import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Stage-0 MAVLink TUI monitor")
    parser.add_argument("--transport", choices=["serial", "udp"], default="serial", help="MAVLink transport")
    parser.add_argument(
        "--serial-path",
        default="/dev/tty.usbmodem01",
        help="Serial device path (used when --transport=serial)",
    )
    parser.add_argument(
        "--connection",
        default=None,
        help="Backward compatible alias for --serial-path (only for serial mode)",
    )
    parser.add_argument(
        "--baud",
        type=int,
        default=57600,
        help="Baud rate for serial endpoints (ignored for UDP/TCP)",
    )
    parser.add_argument(
        "--udp-host",
        default="127.0.0.1",
        help="UDP host (used when --transport=udp and --udp-endpoint is unset)",
    )
    parser.add_argument(
        "--udp-port",
        type=int,
        default=14550,
        help="UDP port (used when --transport=udp and --udp-endpoint is unset)",
    )
    parser.add_argument(
        "--udp-endpoint",
        default=None,
        help="Optional complete UDP endpoint string (e.g. udp:127.0.0.1:14550)",
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)
