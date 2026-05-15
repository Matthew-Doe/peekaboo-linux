from __future__ import annotations

import importlib.util
import shutil
import sys

from peekaboo_linux.backends.input import XdotoolInputBackend, YdotoolInputBackend
from peekaboo_linux.backends.registry import select_backends
from peekaboo_linux.platform import detect_desktop, detect_session_type


def _check(name: str, ok: bool, message: str) -> dict[str, object]:
    return {"name": name, "ok": ok, "message": message}


def _gi_atspi_importable() -> bool:
    try:
        import gi  # type: ignore

        gi.require_version("Atspi", "2.0")
        from gi.repository import Atspi  # noqa: F401
    except Exception:
        return False
    return True


def detect_atspi_binding() -> dict[str, object]:
    if importlib.util.find_spec("pyatspi") is not None:
        return {"ok": True, "binding": "pyatspi", "message": "pyatspi available"}
    if importlib.util.find_spec("gi") is not None and _gi_atspi_importable():
        return {"ok": True, "binding": "gi.repository.Atspi", "message": "gi.repository.Atspi available"}
    return {"ok": False, "binding": None, "message": "no AT-SPI Python binding importable"}


def _input_ready_check(selected_backend: str | None, ydotool: str | None, xdotool: str | None) -> dict[str, object]:
    if selected_backend == "gnome-remote-desktop":
        return _check(
            "input_ready",
            True,
            "gnome-remote-desktop selected; runtime input may require an active remote-desktop session",
        )
    if selected_backend == "ydotool":
        readiness = YdotoolInputBackend(binary=ydotool).ready()
        return _check("input_ready", readiness.ok, readiness.message)
    if selected_backend == "xdotool":
        readiness = XdotoolInputBackend(binary=xdotool).ready()
        return _check("input_ready", readiness.ok, readiness.message)
    if selected_backend:
        return _check("input_ready", True, f"{selected_backend} selected")
    return _check("input_ready", False, "no input backend selected")


def collect_permissions(backend_override: str | None = None) -> dict[str, object]:
    ydotool = shutil.which("ydotool")
    xdotool = shutil.which("xdotool")
    atspi = detect_atspi_binding()
    dbus = importlib.util.find_spec("dbus")
    desktop = detect_desktop()
    session_type = detect_session_type()
    selection = select_backends(desktop=desktop, session_type=session_type, override=backend_override)
    selected_input_backend = selection.backends["input"].selected
    checks = [
        _check("python", sys.version_info >= (3, 12), sys.version.split()[0]),
        _check("at_spi", bool(atspi["ok"]), str(atspi["message"])),
        _check("screenshot_backend", bool(selection.capabilities["screenshot"]["ok"]), "cosmic-screenshot, grim, x11, or xdg-desktop-portal support"),
        _check("screen_backend", bool(selection.capabilities["screen_list"]["ok"]), "cosmic-randr, xrandr, or GDK support"),
        _check("portal", dbus is not None, "dbus available" if dbus else "dbus not importable"),
        _check("ydotool", bool(ydotool), ydotool or "ydotool not found"),
        _input_ready_check(selected_input_backend, ydotool, xdotool),
    ]
    return {"checks": checks, **selection.to_dict()}
