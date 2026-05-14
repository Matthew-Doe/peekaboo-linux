from __future__ import annotations

import subprocess

from peekaboo_linux.models import AppInfo, WindowInfo


def list_apps() -> list[AppInfo]:
    return []


def list_windows() -> list[WindowInfo]:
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
    subprocess.run(["wmctrl", "-ia", window_id], check=True)


def close_window(window_id: str) -> None:
    subprocess.run(["wmctrl", "-ic", window_id], check=True)


def move_window(window_id: str, x: int, y: int) -> None:
    subprocess.run(["wmctrl", "-ir", window_id, "-e", f"0,{x},{y},-1,-1"], check=True)


def resize_window(window_id: str, width: int, height: int) -> None:
    subprocess.run(["wmctrl", "-ir", window_id, "-e", f"0,-1,-1,{width},{height}"], check=True)


def set_window_bounds(window_id: str, x: int, y: int, width: int, height: int) -> None:
    subprocess.run(["wmctrl", "-ir", window_id, "-e", f"0,{x},{y},{width},{height}"], check=True)


def list_workspaces() -> list[dict[str, object]]:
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
    subprocess.run(["wmctrl", "-s", workspace_id], check=True)
