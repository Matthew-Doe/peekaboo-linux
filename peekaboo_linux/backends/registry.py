from __future__ import annotations

import shutil
from dataclasses import dataclass
from typing import Any

from peekaboo_linux.result import error


FEATURES = ["screenshot", "screen_list", "input", "accessibility", "app_list", "window_list", "window_control", "menus", "workspaces", "agent"]
PORTAL_BACKEND = "xdg-desktop-portal"
GNOME_REMOTE_DESKTOP_BACKEND = "gnome-remote-desktop"
GNOME_SHELL_EXTENSION_BACKEND = "gnome-shell-extension"
GIO_DEPENDENCY = "gi.repository.Gio"


@dataclass(frozen=True)
class BackendStatus:
    selected: str | None
    fallback_order: list[str]
    missing_dependencies: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "selected": self.selected,
            "fallback_order": self.fallback_order,
            "missing_dependencies": self.missing_dependencies,
        }


@dataclass(frozen=True)
class BackendSelection:
    session_type: str
    desktop: str
    override: str | None
    backends: dict[str, BackendStatus]
    capabilities: dict[str, dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_type": self.session_type,
            "desktop": self.desktop,
            "override": self.override,
            "backends": {name: status.to_dict() for name, status in self.backends.items()},
            "capabilities": self.capabilities,
        }


def _gdk_available() -> bool:
    try:
        import gi  # type: ignore

        gi.require_version("Gdk", "4.0")
        from gi.repository import Gdk  # noqa: F401
    except Exception:
        return False
    return True


def _gio_available() -> bool:
    try:
        import gi  # type: ignore

        gi.require_version("GLib", "2.0")
        gi.require_version("Gio", "2.0")
        from gi.repository import GLib, Gio  # noqa: F401
    except Exception:
        return False
    return True


def _available(binary: str) -> bool:
    if binary == "gdk":
        return _gdk_available()
    if binary == GIO_DEPENDENCY:
        return _gio_available()
    if binary == GNOME_SHELL_EXTENSION_BACKEND:
        try:
            from peekaboo_linux.backends.gnome_extension import GnomeExtensionClient

            return GnomeExtensionClient().ready()
        except Exception:
            return False
    return shutil.which(binary) is not None


def _normalize_override(override: str | None) -> str | None:
    if override == "portal":
        return PORTAL_BACKEND
    return override


def _status(candidates: list[str], dependency_by_backend: dict[str, str], override: str | None = None) -> BackendStatus:
    fallback_order = [override] if override else candidates
    selected = override if override else next((candidate for candidate in candidates if _available(dependency_by_backend.get(candidate, candidate))), None)
    missing = [dependency_by_backend.get(selected, selected)] if selected and not _available(dependency_by_backend.get(selected, selected)) else []
    return BackendStatus(selected=selected, fallback_order=fallback_order, missing_dependencies=missing)


def _capability(ok: bool, backend: str | None = None) -> dict[str, Any]:
    data: dict[str, Any] = {"ok": ok, "backend": backend}
    if not ok:
        data["error_code"] = "unsupported_capability"
    return data


def select_backends(desktop: str, session_type: str, override: str | None = None) -> BackendSelection:
    override = _normalize_override(override)
    if override == "x11":
        capture = _status(["x11"], {"x11": "python-xlib"}, "x11")
        input_backend = _status(["xdotool"], {"xdotool": "xdotool"}, None)
        screen = _status(["xrandr"], {"xrandr": "xrandr"}, None)
        window = _status(["ewmh"], {"ewmh": "wmctrl"}, None)
    elif override == "xdotool":
        capture = _status(["grim", PORTAL_BACKEND], {"grim": "grim", PORTAL_BACKEND: GIO_DEPENDENCY}, None)
        input_backend = _status(["xdotool"], {"xdotool": "xdotool"}, "xdotool")
        screen = _status(["gdk"], {"gdk": "gdk"}, None)
        window = BackendStatus(selected=None, fallback_order=["at-spi"], missing_dependencies=[])
    elif session_type == "x11":
        capture = _status(["x11"], {"x11": "python-xlib"}, override if override == "x11" else None)
        input_backend = _status(["xdotool"], {"xdotool": "xdotool"}, override if override == "xdotool" else None)
        screen = _status(["xrandr"], {"xrandr": "xrandr"}, override if override == "xrandr" else None)
        window = _status(["ewmh"], {"ewmh": "wmctrl"}, override if override in {"ewmh", "wmctrl"} else None)
    elif desktop == "cosmic":
        capture = _status(
            ["cosmic-screenshot", "grim", PORTAL_BACKEND],
            {"cosmic-screenshot": "cosmic-screenshot", "grim": "grim", PORTAL_BACKEND: GIO_DEPENDENCY},
            override if override in {"cosmic-screenshot", "grim", PORTAL_BACKEND} else None,
        )
        input_backend = _status(["ydotool"], {"ydotool": "ydotool"}, override if override == "ydotool" else None)
        screen = _status(["cosmic-randr", "gdk"], {"cosmic-randr": "cosmic-randr", "gdk": "gdk"}, override if override in {"cosmic-randr", "gdk"} else None)
        window = BackendStatus(selected=None, fallback_order=["at-spi"], missing_dependencies=[])
    elif desktop == "gnome":
        capture = _status([PORTAL_BACKEND], {PORTAL_BACKEND: GIO_DEPENDENCY}, override if override == PORTAL_BACKEND else None)
        input_backend = _status(
            [GNOME_REMOTE_DESKTOP_BACKEND, "ydotool"],
            {GNOME_REMOTE_DESKTOP_BACKEND: GIO_DEPENDENCY, "ydotool": "ydotool"},
            override if override in {GNOME_REMOTE_DESKTOP_BACKEND, "ydotool"} else None,
        )
        screen = _status(["gdk"], {"gdk": "gdk"}, override if override == "gdk" else None)
        extension_selected = GNOME_SHELL_EXTENSION_BACKEND if _available(GNOME_SHELL_EXTENSION_BACKEND) else None
        window = BackendStatus(
            selected=extension_selected,
            fallback_order=[GNOME_SHELL_EXTENSION_BACKEND, "at-spi"],
            missing_dependencies=[] if extension_selected else [GNOME_SHELL_EXTENSION_BACKEND],
        )
    else:
        capture = _status(
            ["grim", PORTAL_BACKEND],
            {"grim": "grim", PORTAL_BACKEND: GIO_DEPENDENCY},
            override if override in {"grim", PORTAL_BACKEND, "x11"} else None,
        )
        input_backend = _status(["ydotool"], {"ydotool": "ydotool"}, override if override == "ydotool" else None)
        screen = _status(["gdk"], {"gdk": "gdk"}, override if override == "gdk" else None)
        window = BackendStatus(selected=None, fallback_order=["at-spi"], missing_dependencies=[])

    backends = {
        "capture": capture,
        "input": input_backend,
        "screen": screen,
        "accessibility": BackendStatus(selected="at-spi", fallback_order=["at-spi"], missing_dependencies=[]),
        "app": BackendStatus(selected="desktop-files", fallback_order=["desktop-files", "at-spi"], missing_dependencies=[]),
        "window": window,
    }
    capabilities = {
        "screenshot": _capability(capture.selected is not None, capture.selected),
        "screen_list": _capability(screen.selected is not None, screen.selected),
        "input": _capability(input_backend.selected is not None, input_backend.selected),
        "accessibility": _capability(True, "at-spi"),
        "app_list": _capability(True, "desktop-files"),
        "window_list": _capability(window.selected is not None or session_type != "unknown", window.selected or "at-spi"),
        "window_control": _capability(window.selected is not None, window.selected),
        "menus": _capability(True, "at-spi"),
        "workspaces": _capability((session_type == "x11" and window.selected is not None) or window.selected == GNOME_SHELL_EXTENSION_BACKEND, window.selected),
        "agent": _capability(True, "builtin"),
    }
    return BackendSelection(session_type=session_type, desktop=desktop, override=override, backends=backends, capabilities=capabilities)


def capability_error(feature: str, desktop: str, session_type: str, backend: str | None) -> dict[str, Any]:
    return error(
        "unsupported_capability",
        f"{feature} is not supported on {desktop} {session_type}",
        {"feature": feature, "desktop": desktop, "session_type": session_type, "backend": backend},
    )
