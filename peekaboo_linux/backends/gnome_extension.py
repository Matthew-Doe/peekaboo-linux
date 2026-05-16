from __future__ import annotations

import json
import shutil
import subprocess
import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from peekaboo_linux.models import Bounds, WindowInfo


GNOME_EXTENSION_UUID = "peekaboo-linux@matthewdoe.local"
BUS_NAME = "org.peekaboo.Linux.GnomeShell"
OBJECT_PATH = "/org/peekaboo/Linux/GnomeShell"
INTERFACE = "org.peekaboo.Linux.GnomeShell"


class UnsupportedCapabilityError(RuntimeError):
    pass


class ElementNotFoundError(RuntimeError):
    pass


def extension_source_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "gnome-shell-extension"


def extension_install_dir(uuid: str = GNOME_EXTENSION_UUID) -> Path:
    return Path.home() / ".local" / "share" / "gnome-shell" / "extensions" / uuid


@dataclass(frozen=True)
class GnomeExtensionClient:
    bus: object | None = None
    variant_factory: Callable[[str, tuple], object] | None = None

    def _gio(self):
        try:
            import gi  # type: ignore

            gi.require_version("GLib", "2.0")
            gi.require_version("Gio", "2.0")
            from gi.repository import GLib, Gio  # type: ignore
        except Exception as exc:  # pragma: no cover - depends on desktop libraries.
            raise UnsupportedCapabilityError(f"gi.repository Gio is required for GNOME extension integration: {exc}") from exc
        return GLib, Gio

    def _bus(self):
        if self.bus is not None:
            return self.bus
        _glib, gio = self._gio()
        bus = gio.bus_get_sync(gio.BusType.SESSION, None)
        if not bus:
            raise UnsupportedCapabilityError("Could not connect to the session bus")
        return bus

    def _variant(self, signature: str, args: tuple) -> object | None:
        if not signature:
            return None
        if self.variant_factory:
            return self.variant_factory(signature, args)
        glib, _gio = self._gio()
        return glib.Variant(signature, args)

    def ready(self) -> bool:
        try:
            glib, gio = self._gio()
            result = self._bus().call_sync(
                "org.freedesktop.DBus",
                "/org/freedesktop/DBus",
                "org.freedesktop.DBus",
                "NameHasOwner",
                glib.Variant("(s)", (BUS_NAME,)),
                None,
                gio.DBusCallFlags.NONE,
                -1,
                None,
            )
            return bool(result.unpack()[0])
        except Exception:
            return False

    def _call_json(self, method: str, signature: str = "", args: tuple = ()) -> dict[str, Any]:
        flags = 0
        if self.bus is None:
            _glib, gio = self._gio()
            flags = gio.DBusCallFlags.NONE
        result = self._bus().call_sync(
            BUS_NAME,
            OBJECT_PATH,
            INTERFACE,
            method,
            self._variant(signature, args),
            None,
            flags,
            -1,
            None,
        )
        raw = result.unpack()[0]
        payload = json.loads(raw)
        if payload.get("ok", True):
            return payload
        error = payload.get("error", {})
        code = error.get("code", "command_failed")
        message = error.get("message", code)
        if code == "element_not_found":
            raise ElementNotFoundError(message)
        if code == "unsupported_capability":
            raise UnsupportedCapabilityError(message)
        raise RuntimeError(message)

    def list_windows(self) -> list[WindowInfo]:
        payload = self._call_json("ListWindows")
        windows: list[WindowInfo] = []
        for item in payload.get("windows", []):
            bounds = item.get("bounds")
            windows.append(
                WindowInfo(
                    id=str(item.get("id", "")),
                    title=str(item.get("title", "")),
                    app=str(item.get("app", "")),
                    bounds=Bounds.from_dict(bounds) if bounds else None,
                )
            )
        return windows

    def focus_window(self, window_id: str) -> None:
        self._call_json("FocusWindow", "(s)", (window_id,))

    def close_window(self, window_id: str) -> None:
        self._call_json("CloseWindow", "(s)", (window_id,))

    def move_window(self, window_id: str, x: int, y: int) -> None:
        self._call_json("MoveWindow", "(sii)", (window_id, x, y))

    def resize_window(self, window_id: str, width: int, height: int) -> None:
        self._call_json("ResizeWindow", "(sii)", (window_id, width, height))

    def set_window_bounds(self, window_id: str, x: int, y: int, width: int, height: int) -> None:
        self._call_json("SetWindowBounds", "(siiii)", (window_id, x, y, width, height))

    def list_workspaces(self) -> list[dict[str, object]]:
        payload = self._call_json("ListWorkspaces")
        return list(payload.get("workspaces", []))

    def switch_workspace(self, workspace_id: str) -> None:
        self._call_json("SwitchWorkspace", "(s)", (workspace_id,))


@dataclass(frozen=True)
class GnomeExtensionManager:
    source_dir: Path = extension_source_dir()
    install_dir: Path = extension_install_dir()
    uuid: str = GNOME_EXTENSION_UUID

    def install(self) -> dict[str, object]:
        if not self.source_dir.exists():
            raise FileNotFoundError(f"GNOME extension source was not found: {self.source_dir}")
        self.install_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(self.source_dir, self.install_dir, dirs_exist_ok=True)
        return {"installed": True, "uuid": self.uuid, "path": str(self.install_dir)}

    def enable(self) -> dict[str, object]:
        subprocess.run(["gnome-extensions", "enable", self.uuid], check=True, capture_output=True, text=True)
        return {"enabled": True, "uuid": self.uuid}

    def disable(self) -> dict[str, object]:
        subprocess.run(["gnome-extensions", "disable", self.uuid], check=True, capture_output=True, text=True)
        return {"enabled": False, "uuid": self.uuid}

    def _enabled(self) -> bool:
        if shutil.which("gnome-extensions") is not None:
            try:
                result = subprocess.run(["gnome-extensions", "list", "--enabled"], check=True, capture_output=True, text=True)
                return self.uuid in result.stdout.splitlines()
            except Exception:
                pass
        try:
            result = subprocess.run(["gsettings", "get", "org.gnome.shell", "enabled-extensions"], check=True, capture_output=True, text=True)
            enabled = ast.literal_eval(result.stdout.strip())
        except Exception:
            return False
        return self.uuid in enabled

    def status(self) -> dict[str, object]:
        from peekaboo_linux.platform import detect_desktop, detect_session_type

        return {
            "available": (self.source_dir / "metadata.json").exists(),
            "installed": self.install_dir.exists(),
            "enabled": self._enabled(),
            "dbus_ready": GnomeExtensionClient().ready(),
            "required": detect_desktop() == "gnome" and detect_session_type() == "wayland",
            "uuid": self.uuid,
        }


def gnome_extension_status() -> dict[str, object]:
    return GnomeExtensionManager().status()


def install_gnome_extension() -> dict[str, object]:
    return GnomeExtensionManager().install()


def enable_gnome_extension() -> dict[str, object]:
    return GnomeExtensionManager().enable()


def disable_gnome_extension() -> dict[str, object]:
    return GnomeExtensionManager().disable()
