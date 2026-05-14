from __future__ import annotations

import importlib.util
import shutil
import sys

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


def collect_permissions(backend_override: str | None = None) -> dict[str, object]:
    grim = shutil.which("grim")
    cosmic_screenshot = shutil.which("cosmic-screenshot")
    cosmic_randr = shutil.which("cosmic-randr")
    ydotool = shutil.which("ydotool")
    atspi = detect_atspi_binding()
    dbus = importlib.util.find_spec("dbus")
    checks = [
        _check("python", sys.version_info >= (3, 12), sys.version.split()[0]),
        _check("at_spi", bool(atspi["ok"]), str(atspi["message"])),
        _check("screenshot_backend", bool(cosmic_screenshot or grim or dbus), "cosmic-screenshot, grim, or portal support"),
        _check("screen_backend", bool(cosmic_randr), "cosmic-randr available" if cosmic_randr else "cosmic-randr not found"),
        _check("portal", dbus is not None, "dbus available" if dbus else "dbus not importable"),
        _check("ydotool", bool(ydotool), ydotool or "ydotool not found"),
        _check("input_ready", bool(ydotool), "ydotool command ready" if ydotool else "install ydotool and run ydotoold"),
    ]
    desktop = detect_desktop()
    session_type = detect_session_type()
    selection = select_backends(desktop=desktop, session_type=session_type, override=backend_override)
    return {"checks": checks, **selection.to_dict()}
