# mavtui (Stage 0)

Textual-based proof-of-concept that validates the architecture described in `add.md`.

## Requirements

- Python 3.12 for development (runtime compatible down to 3.10).
- `uv` CLI (<https://docs.astral.sh/uv/>)

## Setup

```bash
uv sync
```

## Running Stage-1

```bash
uv run python main.py --serial-path /dev/tty.usbmodem01 --baud 57600
```

To listen over UDP instead:

```bash
uv run python main.py --transport udp --udp-host 127.0.0.1 --udp-port 14550
```

## Develop

### Hot reload (Textual dev server)

Textual ships with a dev server that auto-reloads whenever you change the source.  
Use the CLI via `textual run --dev --script main.py` (or `python -m textual …`) so that it
launches our script rather than the demo browser. Forward the same MAVLink arguments to
the app:

```bash
textual run --dev --script main.py -- --serial-path /dev/tty.usbmodem01 --baud 57600
```

This watches your working tree for changes (Python, CSS, etc.) and restarts the app automatically.
The stylesheet now lives in `mavtui/styles/main.tcss`, so edits there will hot-reload immediately.

Flags:

- `--serial-path` / `--connection`: Serial device path (use `--connection` for backward compatibility).
- `--transport`: `serial` or `udp`, defaults to `serial`.
- `--baud`: Only used for serial targets.
- `--udp-host` / `--udp-port` or `--udp-endpoint`: Configure UDP listeners.

## Stage 1 UI

- **Message table** (left): shows message name, observed frequency (Hz), total count, and age of last update.
- **Detail pane** (right): pretty-printed JSON of the currently selected message so you can inspect every field.
- Use arrow keys/enter/mouse to select any topic; the detail pane updates immediately with the full payload.
- Bottom footer now displays the live UI refresh FPS just before the palette shortcut.

The UI shows:

- Connection health (green when heartbeats land).
- Count of received HEARTBEATs.
- The last MAVLink message type.

Backend worker (pymavlink) and UI (Textual) are decoupled via a thread-safe store so rendering stays smooth regardless of MAVLink rate.
