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

