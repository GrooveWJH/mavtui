"""Command-line helpers."""

from __future__ import annotations

import argparse
from importlib.metadata import PackageNotFoundError, version
from textwrap import dedent

from .transport import DEFAULT_CONNECTION

DESCRIPTION = dedent(
    """\
    MAVLink TUI Inspector - A lightweight terminal tool for monitoring MAVLink streams.

    Connection strings:
      - serial:///dev/ttyUSB0[:BAUD]
      - udp:IP:PORT
      - tcp:IP:PORT
    """
)

EXAMPLES = dedent(
    """\
    Examples:
      # Connect to local simulation (default)
      mavtui

      # Connect to a specific UDP port
      mavtui udp:192.168.1.10:14550

      # Connect to a serial device (Linux)
      mavtui serial:///dev/ttyUSB0:921600

      # Connect to a serial device (macOS) with explicit baud flag
      mavtui /dev/tty.usbmodem01 -b 57600
    """
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mavtui",
        description=DESCRIPTION,
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "connection",
        nargs="?",
        default=DEFAULT_CONNECTION,
        metavar="connection",
        help=f"Connection string (default: {DEFAULT_CONNECTION}).",
    )
    parser.add_argument(
        "-b",
        "--baud",
        type=int,
        default=57600,
        help="Override baud rate for serial transport (default: 57600).",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"%(prog)s {_get_version()}",
        help="Show version and exit.",
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


def _get_version() -> str:
    try:
        return version("mavtui")
    except PackageNotFoundError:
        return "0.0.0.dev0"
