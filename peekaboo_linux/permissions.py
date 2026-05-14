from __future__ import annotations

import importlib.util
import shutil
import sys


def _check(name: str, ok: bool, message: str) -> dict[str, object]:
    return {"name": name, "ok": ok, "message": message}


def collect_permissions() -> dict[str, object]:
    grim = shutil.which("grim")
    cosmic_screenshot = shutil.which("cosmic-screenshot")
    cosmic_randr = shutil.which("cosmic-randr")
    ydotool = shutil.which("ydotool")
    pyatspi = importlib.util.find_spec("pyatspi")
    dbus = importlib.util.find_spec("dbus")
    checks = [
        _check("python", sys.version_info >= (3, 12), sys.version.split()[0]),
        _check("at_spi", pyatspi is not None, "pyatspi available" if pyatspi else "pyatspi not importable"),
        _check("screenshot_backend", bool(cosmic_screenshot or grim or dbus), "cosmic-screenshot, grim, or portal support"),
        _check("screen_backend", bool(cosmic_randr), "cosmic-randr available" if cosmic_randr else "cosmic-randr not found"),
        _check("portal", dbus is not None, "dbus available" if dbus else "dbus not importable"),
        _check("ydotool", bool(ydotool), ydotool or "ydotool not found"),
        _check("input_ready", bool(ydotool), "ydotool command ready" if ydotool else "install ydotool and run ydotoold"),
    ]
    return {"checks": checks}

