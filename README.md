# mavtui (Stage 0)

Textual-based proof-of-concept that validates the architecture described in `add.md`.

## Requirements

- Python 3.12 for development (runtime compatible down to 3.10).
- `uv` CLI (<https://docs.astral.sh/uv/>)

## Setup

```bash
uv sync
```

## Running Stage-0

```bash
uv run python main.py --connection /dev/tty.usbmodem01 --baud 57600
```

Flags:

- `--connection`: Pymavlink connection string (serial path or `udp:host:port`).
- `--baud`: Only used for serial targets.

The UI shows:

- Connection health (green when heartbeats land).
- Count of received HEARTBEATs.
- The last MAVLink message type.

Backend worker (pymavlink) and UI (Textual) are decoupled via a thread-safe store so rendering stays smooth regardless of MAVLink rate.
