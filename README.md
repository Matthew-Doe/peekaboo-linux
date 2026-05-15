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

## GNOME Wayland Smoke Target

For GNOME Wayland desktop testing, the current working target is a privileged
Ubuntu 24.04 container with GNOME Shell 46, Mutter 46, PipeWire, and
`gnome-remote-desktop` installed.

Current local target:

- Container: `peekaboo-gnome-wayland`
- Image checkpoint: `peekaboo-gnome-wayland:gnome46-grd`
- User: `peekaboo`
- Password: `peekaboo`
- GNOME Wayland compositor:
  `gnome-shell --wayland --headless --virtual-monitor 1920x1080`
- Remote desktop: RDP on host port `3390` mapped to container port `3389`

Useful checks:

```bash
rtk docker ps --filter name=peekaboo-gnome-wayland
rtk docker exec peekaboo-gnome-wayland pgrep -af 'gnome-shell|gnome-remote'
rtk docker exec peekaboo-gnome-wayland netstat -ltnp
rtk docker exec peekaboo-gnome-wayland runuser -u peekaboo -- env XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus systemctl --user status gnome-remote-desktop-headless.service --no-pager
```

Notes:

- `@hrrrsn/mcp-vnc` is installed globally as `mcp-vnc`.
- Ubuntu 24.04's `grdctl` build exposes RDP commands but no VNC commands, even
  though the daemon and schemas contain VNC-related options.
- In this setup, `gnome-remote-desktop` starts RDP once the headless GNOME Shell
  Wayland compositor is running. It does not open a VNC listener on `5900`, so
  `mcp-vnc` cannot drive this GNOME Wayland target directly.
- To use `mcp-vnc` with GNOME Wayland, use a GNOME Remote Desktop build with VNC
  backend control exposed, or add an RDP-capable MCP/controller path for GNOME
  Wayland smoke testing.
