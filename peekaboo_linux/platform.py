from __future__ import annotations

import os


def detect_session_type(env: dict[str, str] | None = None) -> str:
    environ = env if env is not None else os.environ
    session_type = environ.get("XDG_SESSION_TYPE", "").lower()
    if session_type in {"wayland", "x11"}:
        return session_type
    if environ.get("WAYLAND_DISPLAY"):
        return "wayland"
    if environ.get("DISPLAY"):
        return "x11"
    return "unknown"


def detect_desktop(env: dict[str, str] | None = None) -> str:
    environ = env if env is not None else os.environ
    raw = (environ.get("XDG_CURRENT_DESKTOP") or environ.get("XDG_SESSION_DESKTOP") or "").lower()
    if "cosmic" in raw:
        return "cosmic"
    if "gnome" in raw:
        return "gnome"
    return "generic"
