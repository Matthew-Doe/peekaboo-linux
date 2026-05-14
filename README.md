# Peekaboo Linux

Peekaboo Linux is a Python 3.12 CLI and Node 22 MCP adapter for desktop automation on Linux, targeting COSMIC Wayland first.

## MVP Commands

- `peekaboo image --mode screen --path FILE|-`
- `peekaboo see --json`
- `peekaboo click --on ELEMENT_OR_LABEL`
- `peekaboo type TEXT`
- `peekaboo hotkey CTRL ALT T`
- `peekaboo scroll --dy -5`
- `peekaboo list apps --json`
- `peekaboo list windows --json`
- `peekaboo permissions status --json`

## Development

```bash
rtk python3 -m pytest -q
rtk npm test
```
