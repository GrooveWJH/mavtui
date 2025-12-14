# mavtui

🚧 **Preview Only**

`main` intentionally stays minimal while we finish the new Textual + pymavlink rewrite.

To experiment with the current Stage‑0 TUI, switch to the `dev` branch:

```bash
git checkout dev
uv sync
uv run python main.py --connection /dev/tty.usbmodem01 --baud 57600
```

Feedback is welcome while we prepare the first release!
