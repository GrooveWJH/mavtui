#!.venv/bin/python
"""Entry point for local development."""

from mavtui.app import MavTuiApp
from mavtui.cli import parse_args
from mavtui.transport import build_connection_settings


def main() -> None:
    args = parse_args()
    settings = build_connection_settings(args)
    app = MavTuiApp(settings=settings)
    app.run()


if __name__ == "__main__":
    main()
