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
uv run python main.py
```

Customize the endpoint with MAVLink connection strings:

```bash
# Specific UDP endpoint
uv run python main.py udp:192.168.1.10:14550

# Serial device (Linux)
uv run python main.py serial:///dev/ttyUSB0:921600

# Serial device (macOS) with explicit baud flag
uv run python main.py /dev/tty.usbmodem01 -b 57600
```

## Develop

### Hot reload (Textual dev server)

Textual ships with a dev server that auto-reloads whenever you change the source.  
Use the CLI via `textual run --dev --script main.py` (or `python -m textual …`) so that it
launches our script rather than the demo browser. Forward the same MAVLink arguments to
the app:

```bash
textual run --dev --script main.py -- serial:///dev/ttyUSB0:921600
```

This watches your working tree for changes (Python, CSS, etc.) and restarts the app automatically.
The stylesheet now lives in `mavtui/styles/main.tcss`, so edits there will hot-reload immediately.

### Connection strings & options

`mavtui [connection] [-b BAUD]`

- Default connection: `udp:127.0.0.1:14550` (ideal for SITL).
- Serial helpers: `serial:///dev/ttyUSB0[:BAUD]`, plain paths like `/dev/tty.usbmodem01` or `COM5`,
  with optional `-b/--baud` to override (default 57600).
- UDP/TCP: `udp:HOST:PORT` or `tcp:HOST:PORT`.
- `-v/--version` prints the current app version and exits.

### Packaging (macOS arm64)

Build a self-contained binary with Nuitka:

```bash
uv run python3 -m nuitka \
  --onefile \
  --jobs=8 \
  --output-filename=mavtui-nuitka \
  --output-dir=package/dist/nuitka \
  --include-data-dir=mavtui/styles=mavtui/styles \
  main.py
```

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
