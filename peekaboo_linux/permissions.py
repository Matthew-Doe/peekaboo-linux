from __future__ import annotations

import importlib.util
import shutil
import sys

from peekaboo_linux.backends.gnome_extension import gnome_extension_status
from peekaboo_linux.backends.input import GnomeRemoteDesktopBackend, PortalTokenStore, XdotoolInputBackend, YdotoolInputBackend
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


def gnome_input_portal_status() -> dict[str, object]:
    return PortalTokenStore().status()


def setup_gnome_input_permissions() -> dict[str, object]:
    return GnomeRemoteDesktopBackend.auto().setup()


def _input_ready_check(
    selected_backend: str | None,
    ydotool: str | None,
    xdotool: str | None,
    portal_status: dict[str, object] | None = None,
) -> dict[str, object]:
    if selected_backend == "gnome-remote-desktop":
        if portal_status and portal_status.get("configured"):
            return _check("input_ready", True, "gnome-remote-desktop restore token is configured")
        readiness = YdotoolInputBackend(binary=ydotool).ready()
        if readiness.ok:
            return _check("input_ready", True, "gnome-remote-desktop setup is missing; ydotool fallback is configured")
        return _check("input_ready", False, "gnome-remote-desktop setup is missing and ydotool fallback is not configured")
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
    portal_status = gnome_input_portal_status() if desktop == "gnome" else {"configured": False, "path": ""}
    extension_status = gnome_extension_status() if desktop == "gnome" else {"dbus_ready": False}
    ydotool_readiness = YdotoolInputBackend(binary=ydotool).ready()
    checks = [
        _check("python", sys.version_info >= (3, 12), sys.version.split()[0]),
        _check("at_spi", bool(atspi["ok"]), str(atspi["message"])),
        _check("screenshot_backend", bool(selection.capabilities["screenshot"]["ok"]), "cosmic-screenshot, grim, x11, or xdg-desktop-portal support"),
        _check("screen_backend", bool(selection.capabilities["screen_list"]["ok"]), "cosmic-randr, xrandr, or GDK support"),
        _check("portal", dbus is not None, "dbus available" if dbus else "dbus not importable"),
        _check("ydotool", bool(ydotool), ydotool or "ydotool not found"),
        _input_ready_check(selected_input_backend, ydotool, xdotool, portal_status),
    ]
    if desktop == "gnome":
        checks.extend(
            [
                _check("gnome_input_portal_token", bool(portal_status.get("configured")), str(portal_status.get("path", ""))),
                _check("gnome_input_ydotool_fallback", ydotool_readiness.ok, ydotool_readiness.message),
                _check("gnome_extension_dbus", bool(extension_status.get("dbus_ready")), "GNOME Shell extension D-Bus is ready" if extension_status.get("dbus_ready") else "GNOME Shell extension D-Bus is not ready"),
            ]
        )
    gnome = {
        "input": {
            "fallback_order": selection.backends["input"].fallback_order if desktop == "gnome" else [],
            "portal_restore_token": bool(portal_status.get("configured")),
            "ydotool_fallback": ydotool_readiness.ok,
        },
        "extension": extension_status,
    }
    return {"checks": checks, "gnome": gnome, **selection.to_dict()}
