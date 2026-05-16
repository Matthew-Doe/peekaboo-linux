# Peekaboo Linux

Peekaboo Linux is a Python 3.12 CLI and Node 22 MCP adapter for desktop automation on Linux, targeting real, logged-in Wayland user sessions on COSMIC and GNOME.

It is not intended for headless desktop automation. Headless GNOME or VNC-based setups are useful as repeatable smoke harnesses for parser behavior, AT-SPI discovery, backend selection, and structured failure handling, but they are not production targets and are not release gates. A screenshot or input failure in a headless harness is only a production blocker if the same failure reproduces inside a real user session.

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

## Production Gate

Production support requires smoke testing inside real user sessions on both GNOME Wayland and COSMIC Wayland. The expected public backend labels are:

- GNOME screenshot: `xdg-desktop-portal`
- GNOME input: `gnome-remote-desktop`
- GNOME window/workspace parity: `gnome-shell-extension`
- COSMIC screenshot: `cosmic-screenshot`, falling back to `grim` or `xdg-desktop-portal`
- COSMIC input: `ydotool`

Run these checks inside a logged-in GNOME Wayland session:

```bash
rtk python3 -m peekaboo_linux.cli permissions status --json
rtk python3 -m peekaboo_linux.cli permissions setup gnome-input --json
rtk python3 -m peekaboo_linux.cli gnome-extension install --json
rtk python3 -m peekaboo_linux.cli gnome-extension enable --json
rtk python3 -m peekaboo_linux.cli gnome-extension status --json
rtk python3 -m peekaboo_linux.cli image --mode screen --path - --json
rtk python3 -m peekaboo_linux.cli list screens --json
rtk python3 -m peekaboo_linux.cli see --json
rtk python3 -m peekaboo_linux.cli menu list --json
rtk python3 -m peekaboo_linux.cli dialog list --json
rtk python3 -m peekaboo_linux.cli window list --json
rtk python3 -m peekaboo_linux.cli click --x 100 --y 100 --json
rtk python3 -m peekaboo_linux.cli move --x 120 --y 120 --json
rtk python3 -m peekaboo_linux.cli drag --from 100,100 --to 200,200 --json
rtk python3 -m peekaboo_linux.cli type hello --json
rtk python3 -m peekaboo_linux.cli hotkey ctrl l --json
rtk python3 -m peekaboo_linux.cli scroll --dy -5 --json
rtk python3 -m peekaboo_linux.cli window move WINDOW_ID --x 10 --y 10 --json
rtk python3 -m peekaboo_linux.cli window resize WINDOW_ID --width 800 --height 600 --json
rtk python3 -m peekaboo_linux.cli window set-bounds WINDOW_ID --bounds 10,10,800,600 --json
rtk python3 -m peekaboo_linux.cli space list --json
rtk python3 -m peekaboo_linux.cli space switch WORKSPACE_ID --json
```

Run these checks inside a logged-in COSMIC Wayland session:

```bash
rtk python3 -m peekaboo_linux.cli permissions status --json
rtk python3 -m peekaboo_linux.cli image --mode screen --path - --json
rtk python3 -m peekaboo_linux.cli image --mode area --area 0,0,100,100 --path - --json
rtk python3 -m peekaboo_linux.cli list screens --json
rtk python3 -m peekaboo_linux.cli see --json
rtk python3 -m peekaboo_linux.cli click --x 100 --y 100 --json
rtk python3 -m peekaboo_linux.cli move --x 120 --y 120 --json
rtk python3 -m peekaboo_linux.cli drag --from 100,100 --to 200,200 --json
rtk python3 -m peekaboo_linux.cli scroll --dy -5 --json
```

On COSMIC, input injection is only expected to work when `ydotoold` is running or direct `/dev/uinput` access is configured for the user. Known unsupported desktop limits should return `unsupported_capability`; unexpected execution failures should be reserved for real command failures.

### GNOME Wayland Setup

GNOME Wayland users already run Mutter as their primary desktop compositor; Peekaboo does not require installing or replacing Mutter. Input goes through the public XDG RemoteDesktop portal and is opt-in:

```bash
rtk python3 -m peekaboo_linux.cli permissions setup gnome-input --json
```

That command may show the GNOME portal prompt. If permission is granted, Peekaboo stores the returned restore token under the XDG state directory, normally `~/.local/state/peekaboo-linux/gnome-input.json`. Normal input commands do not start the setup prompt themselves. They first try the restored `gnome-remote-desktop` portal session and then fall back to `ydotool` when `ydotoold` or `/dev/uinput` is configured. If neither path is usable, input commands return `unsupported_capability`.

Absolute pointer commands such as `click`, `move`, and `drag` need a portal screencast stream because GNOME expects absolute coordinates in the selected stream's logical coordinate space. Keyboard commands and scroll commands do not need a stream, but they still require a restored RemoteDesktop session.

Full GNOME Wayland window and workspace parity requires the optional GNOME Shell extension shipped in `gnome-shell-extension/`:

```bash
rtk python3 -m peekaboo_linux.cli gnome-extension install --json
rtk python3 -m peekaboo_linux.cli gnome-extension enable --json
rtk python3 -m peekaboo_linux.cli gnome-extension status --json
```

When the extension D-Bus service is ready, Peekaboo uses backend label `gnome-shell-extension` for window list, focus, close, move, resize, set-bounds, workspace list, and workspace switch. Without the extension, window listing/focus/close can still fall back to AT-SPI, while geometry and workspace commands return `unsupported_capability`.

## Headless GNOME Harness

For repeatable GNOME Wayland harness testing, the current working target is a privileged
Ubuntu 24.04 container with GNOME Shell 46, Mutter 46, PipeWire, and
`gnome-remote-desktop` installed. The local image uses a rebuilt Ubuntu
`gnome-remote-desktop` package with the VNC backend enabled; the stock Ubuntu
24.04 package exposes RDP only through `grdctl`. VNC is only the observation and
control path for this harness; Peekaboo smoke commands should be run inside the
container as the `peekaboo` user against the GNOME Wayland session. This target
does not replace real logged-in GNOME Wayland release testing.

Current local target:

- Container: `peekaboo-gnome-wayland`
- Image checkpoint: `peekaboo-gnome-wayland:gnome46-grd-vnc`
- User: `peekaboo`
- Password: `peekaboo`
- GNOME Wayland compositor:
  `gnome-shell --wayland --headless --virtual-monitor 1920x1080`
- VNC: host port `5902` mapped to container port `5900`
- RDP: host port `3390` mapped to container port `3389`

Start or recreate the target:

```bash
rtk docker run -d --name peekaboo-gnome-wayland --privileged --cgroupns=host -p 5902:5900 -p 3390:3389 -v /sys/fs/cgroup:/sys/fs/cgroup:rw peekaboo-gnome-wayland:gnome46-grd-vnc /sbin/init
rtk docker exec -d peekaboo-gnome-wayland bash -lc 'runuser -u peekaboo -- env XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus MUTTER_DEBUG_DUMMY_MODE_SPECS=1920x1080 G_MESSAGES_DEBUG=all gnome-shell --wayland --headless --virtual-monitor 1920x1080 > /tmp/gnome-shell-headless.log 2>&1'
```

Use it through `mcp-vnc`:

```bash
rtk env VNC_HOST=127.0.0.1 VNC_PORT=5902 VNC_PASSWORD=peekaboo mcp-vnc
```

MCP server configuration:

```json
{
  "mcpServers": {
    "vnc-controller": {
      "type": "stdio",
      "command": "mcp-vnc",
      "env": {
        "VNC_HOST": "127.0.0.1",
        "VNC_PORT": "5902",
        "VNC_PASSWORD": "peekaboo"
      }
    }
  }
}
```

Desktop access checks:

```bash
rtk docker ps --filter name=peekaboo-gnome-wayland
rtk docker exec peekaboo-gnome-wayland pgrep -af 'gnome-shell|gnome-remote'
rtk docker exec peekaboo-gnome-wayland netstat -ltnp
rtk docker exec peekaboo-gnome-wayland bash -lc 'exec 3<>/dev/tcp/127.0.0.1/5900; dd bs=12 count=1 <&3 2>/dev/null'
rtk docker exec peekaboo-gnome-wayland runuser -u peekaboo -- env XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus systemctl --user status gnome-remote-desktop-headless.service --no-pager
rtk bash -lc 'printf '\''{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}\n'\'' | env VNC_HOST=127.0.0.1 VNC_PORT=5902 VNC_PASSWORD=peekaboo mcp-vnc'
```

Run Peekaboo against the GNOME Wayland session:

```bash
rtk docker exec peekaboo-gnome-wayland bash -lc 'cd /tmp/peekaboo-linux-test && runuser -u peekaboo -- env HOME=/home/peekaboo PYTHONPATH=/tmp/peekaboo-linux-test XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=GNOME python3 -m peekaboo_linux.cli permissions status --json'
rtk docker exec peekaboo-gnome-wayland bash -lc 'cd /tmp/peekaboo-linux-test && runuser -u peekaboo -- env HOME=/home/peekaboo PYTHONPATH=/tmp/peekaboo-linux-test XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=GNOME python3 -m peekaboo_linux.cli list screens --json'
rtk docker exec peekaboo-gnome-wayland bash -lc 'cd /tmp/peekaboo-linux-test && runuser -u peekaboo -- env HOME=/home/peekaboo PYTHONPATH=/tmp/peekaboo-linux-test XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=GNOME python3 -m peekaboo_linux.cli see --json'
rtk docker exec peekaboo-gnome-wayland bash -lc 'cd /tmp/peekaboo-linux-test && runuser -u peekaboo -- env HOME=/home/peekaboo PYTHONPATH=/tmp/peekaboo-linux-test XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=GNOME python3 -m peekaboo_linux.cli window list --json'
rtk docker exec peekaboo-gnome-wayland bash -lc 'cd /tmp/peekaboo-linux-test && runuser -u peekaboo -- env HOME=/home/peekaboo PYTHONPATH=/tmp/peekaboo-linux-test XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=GNOME python3 -m peekaboo_linux.cli app list --json'
rtk docker exec peekaboo-gnome-wayland bash -lc 'cd /tmp/peekaboo-linux-test && runuser -u peekaboo -- env HOME=/home/peekaboo PYTHONPATH=/tmp/peekaboo-linux-test XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=GNOME python3 -m peekaboo_linux.cli menu list --json'
rtk docker exec peekaboo-gnome-wayland bash -lc 'cd /tmp/peekaboo-linux-test && runuser -u peekaboo -- env HOME=/home/peekaboo PYTHONPATH=/tmp/peekaboo-linux-test XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=GNOME python3 -m peekaboo_linux.cli dialog list --json'
```

Current GNOME Wayland smoke expectations:

- `permissions status --json`: detects `session_type=wayland`,
  `desktop=gnome`, AT-SPI, and GDK screen listing. GNOME screenshot capability
  is reported as `xdg-desktop-portal` when portal dependencies are present, and
  GNOME input fallback order is `gnome-remote-desktop`, then `ydotool`.
  Runtime command results still define what this headless target can actually
  exercise.
- `list screens --json`: returns `Meta-0` / `MetaVirtualMonitor` at
  `1920x1080`.
- `see --json`: captures the GNOME Shell AT-SPI tree and writes a snapshot.
- `window list --json`: returns GNOME Shell extension windows when the
  extension D-Bus service is ready, otherwise AT-SPI window/frame entries.
- `app list --json`: returns desktop-file applications from
  `/usr/share/applications`.
- `menu list --json` and `dialog list --json`: return AT-SPI-derived results
  after a snapshot.
- `image --mode screen --path - --json`: returns `unsupported_capability` because
  the portal screenshot interface is unavailable in this headless target.
- `type`, `hotkey`, `press`, `scroll`, `click`, `move`, and `drag` should
  succeed through the restored RemoteDesktop portal session after
  `permissions setup gnome-input`; when setup is missing or restore fails, they
  fall back to configured `ydotool`.
- `window focus` and `window close` use the extension when available, then
  AT-SPI. Missing window ids return `element_not_found`.
- `window move`, `window resize`, `window set-bounds`, `space list`, and
  `space switch` require the extension. Without it they return
  `unsupported_capability`.

Notes:

- `@hrrrsn/mcp-vnc` is installed globally as `mcp-vnc`.
- VNC is configured for password authentication on `5900` in the container.
- `grdctl --headless status --show-credentials` may log a TPM initialization
  warning in this container and fall back to GKeyFile credential storage.
- The user headless service should report `VNC server started`; RDP may also be
  active through the system daemon on port `3389`.
