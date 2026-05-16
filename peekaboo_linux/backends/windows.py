from __future__ import annotations

import configparser
import subprocess
from pathlib import Path

from peekaboo_linux.backends.accessibility import close_atspi_element, focus_atspi_element, snapshot_accessibility_tree
from peekaboo_linux.backends.gnome_extension import GnomeExtensionClient, UnsupportedCapabilityError
from peekaboo_linux.models import AppInfo, UIElement, WindowInfo
from peekaboo_linux.platform import detect_desktop, detect_session_type


DESKTOP_ENTRY_DIRS = [
    Path("/usr/local/share/applications"),
    Path("/usr/share/applications"),
]


def list_apps() -> list[AppInfo]:
    apps: list[AppInfo] = []
    seen: set[str] = set()
    for directory in DESKTOP_ENTRY_DIRS:
        if not directory.exists():
            continue
        for path in sorted(directory.glob("*.desktop")):
            if path.name in seen:
                continue
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            parser.optionxform = str
            try:
                parser.read(path, encoding="utf-8")
            except configparser.Error:
                continue
            if not parser.has_section("Desktop Entry"):
                continue
            entry = parser["Desktop Entry"]
            if entry.get("Type", "Application") != "Application":
                continue
            if entry.getboolean("Hidden", fallback=False):
                continue
            name = entry.get("Name", path.stem)
            apps.append(AppInfo(id=path.name, name=name))
            seen.add(path.name)
    return sorted(apps, key=lambda app: app.name.lower())


def _flatten(elements: list[UIElement]):
    for element in elements:
        yield element
        yield from _flatten(element.children)


def _list_atspi_windows() -> list[WindowInfo]:
    snapshot = snapshot_accessibility_tree()
    windows: list[WindowInfo] = []
    for app in snapshot.elements:
        app_name = app.label or app.id
        for element in _flatten(app.children):
            if "window" not in element.role.lower() and "frame" not in element.role.lower():
                continue
            windows.append(
                WindowInfo(
                    id=element.id,
                    title=element.label or app_name,
                    app=app_name,
                    bounds=element.bounds,
                )
            )
    return windows


def _gnome_extension_client() -> GnomeExtensionClient | None:
    if detect_desktop() != "gnome" or detect_session_type() != "wayland":
        return None
    client = GnomeExtensionClient()
    return client if client.ready() else None


def list_windows() -> list[WindowInfo]:
    if detect_session_type() != "x11":
        extension = _gnome_extension_client()
        if extension:
            return extension.list_windows()
        try:
            return _list_atspi_windows()
        except Exception:
            return []
    try:
        completed = subprocess.run(["wmctrl", "-l"], check=True, capture_output=True, text=True)
    except Exception:
        return []
    windows: list[WindowInfo] = []
    for line in completed.stdout.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4:
            windows.append(WindowInfo(id=parts[0], title=parts[3], app=""))
    return windows


def launch_app(app_id: str) -> None:
    subprocess.run(["gtk-launch", app_id], check=True)


def switch_app(app_id: str) -> None:
    subprocess.run(["wmctrl", "-xa", app_id], check=True)


def quit_app(app_id: str) -> None:
    subprocess.run(["pkill", "-f", app_id], check=True)


def focus_window(window_id: str) -> None:
    if detect_session_type() != "x11":
        extension = _gnome_extension_client()
        if extension:
            extension.focus_window(window_id)
            return
        if not focus_atspi_element(window_id):
            raise RuntimeError(f"Could not focus AT-SPI window {window_id}")
        return
    try:
        subprocess.run(["wmctrl", "-ia", window_id], check=True)
    except Exception:
        if not focus_atspi_element(window_id):
            raise


def close_window(window_id: str) -> None:
    if detect_session_type() != "x11":
        extension = _gnome_extension_client()
        if extension:
            extension.close_window(window_id)
            return
        if not close_atspi_element(window_id):
            raise RuntimeError(f"Could not close AT-SPI window {window_id}")
        return
    try:
        subprocess.run(["wmctrl", "-ic", window_id], check=True)
    except Exception:
        if not close_atspi_element(window_id):
            raise


def move_window(window_id: str, x: int, y: int) -> None:
    if detect_session_type() != "x11":
        extension = _gnome_extension_client()
        if extension:
            extension.move_window(window_id, x, y)
            return
        raise UnsupportedCapabilityError("GNOME Wayland window geometry requires the Peekaboo GNOME Shell extension")
    subprocess.run(["wmctrl", "-ir", window_id, "-e", f"0,{x},{y},-1,-1"], check=True)


def resize_window(window_id: str, width: int, height: int) -> None:
    if detect_session_type() != "x11":
        extension = _gnome_extension_client()
        if extension:
            extension.resize_window(window_id, width, height)
            return
        raise UnsupportedCapabilityError("GNOME Wayland window geometry requires the Peekaboo GNOME Shell extension")
    subprocess.run(["wmctrl", "-ir", window_id, "-e", f"0,-1,-1,{width},{height}"], check=True)


def set_window_bounds(window_id: str, x: int, y: int, width: int, height: int) -> None:
    if detect_session_type() != "x11":
        extension = _gnome_extension_client()
        if extension:
            extension.set_window_bounds(window_id, x, y, width, height)
            return
        raise UnsupportedCapabilityError("GNOME Wayland window geometry requires the Peekaboo GNOME Shell extension")
    subprocess.run(["wmctrl", "-ir", window_id, "-e", f"0,{x},{y},{width},{height}"], check=True)


def list_workspaces() -> list[dict[str, object]]:
    if detect_session_type() != "x11":
        extension = _gnome_extension_client()
        if extension:
            return extension.list_workspaces()
        raise UnsupportedCapabilityError("GNOME Wayland workspaces require the Peekaboo GNOME Shell extension")
    try:
        completed = subprocess.run(["wmctrl", "-d"], check=True, capture_output=True, text=True)
    except Exception:
        return []
    spaces: list[dict[str, object]] = []
    for line in completed.stdout.splitlines():
        parts = line.split(None, 9)
        if len(parts) >= 2:
            spaces.append({"id": parts[0], "name": parts[-1], "current": "*" in parts})
    return spaces


def switch_workspace(workspace_id: str) -> None:
    if detect_session_type() != "x11":
        extension = _gnome_extension_client()
        if extension:
            extension.switch_workspace(workspace_id)
            return
        raise UnsupportedCapabilityError("GNOME Wayland workspaces require the Peekaboo GNOME Shell extension")
    subprocess.run(["wmctrl", "-s", workspace_id], check=True)
