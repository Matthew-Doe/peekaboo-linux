from __future__ import annotations

import os
import json
import shutil
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from peekaboo_linux.config import default_state_dir

KEY_NAMES = {
    "control": "ctrl",
    "ctrl": "ctrl",
    "alt": "alt",
    "shift": "shift",
    "super": "super",
    "meta": "super",
    "enter": "enter",
    "return": "enter",
    "esc": "esc",
    "escape": "esc",
    "tab": "tab",
}


@dataclass(frozen=True)
class Readiness:
    ok: bool
    message: str


def _ydotoold_running() -> bool:
    if shutil.which("pgrep") is None:
        return False
    result = subprocess.run(["pgrep", "-x", "ydotoold"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    return result.returncode == 0


def _uinput_available() -> bool:
    path = Path("/dev/uinput")
    return path.exists() and os.access(path, os.W_OK)


@dataclass(frozen=True)
class YdotoolInputBackend:
    binary: str | None = "ydotool"

    @classmethod
    def auto(cls) -> "YdotoolInputBackend":
        return cls(binary=shutil.which("ydotool"))

    def ready(self) -> Readiness:
        if not self.binary:
            return Readiness(False, "ydotool binary was not found")
        if not _ydotoold_running() and not _uinput_available():
            return Readiness(False, "ydotool is installed but ydotoold is not running and /dev/uinput is unavailable")
        return Readiness(True, "ydotool backend is configured")

    def click_commands(self, x: int, y: int) -> list[list[str]]:
        return [
            [self.binary or "ydotool", "mousemove", str(x), str(y)],
            [self.binary or "ydotool", "click", "1"],
        ]

    def click(self, x: int, y: int) -> None:
        for command in self.click_commands(x, y):
            self.run(command)

    def move_commands(self, x: int, y: int) -> list[list[str]]:
        return [[self.binary or "ydotool", "mousemove", str(x), str(y)]]

    def move(self, x: int, y: int) -> None:
        for command in self.move_commands(x, y):
            self.run(command)

    def drag_commands(self, from_x: int, from_y: int, to_x: int, to_y: int) -> list[list[str]]:
        return [
            [self.binary or "ydotool", "mousemove", str(from_x), str(from_y)],
            [self.binary or "ydotool", "click", "0x40"],
            [self.binary or "ydotool", "mousemove", str(to_x), str(to_y)],
            [self.binary or "ydotool", "click", "0x80"],
        ]

    def drag(self, from_x: int, from_y: int, to_x: int, to_y: int) -> None:
        for command in self.drag_commands(from_x, from_y, to_x, to_y):
            self.run(command)

    def type_command(self, text: str) -> list[str]:
        return [self.binary or "ydotool", "type", text]

    def type(self, text: str) -> None:
        self.run(self.type_command(text))

    def hotkey_command(self, keys: list[str]) -> list[str]:
        known_keys = set(KEY_NAMES) | set("abcdefghijklmnopqrstuvwxyz0123456789")
        normalized = []
        for key in keys:
            k = KEY_NAMES.get(key.lower(), key.lower())
            if k not in known_keys:
                raise ValueError(f"Unknown key: {key!r}")
            normalized.append(k)
        return [self.binary or "ydotool", "key", "+".join(normalized)]

    def hotkey(self, keys: list[str]) -> None:
        self.run(self.hotkey_command(keys))

    def press_command(self, keys: list[str]) -> list[str]:
        return self.hotkey_command(keys)

    def press(self, keys: list[str]) -> None:
        self.run(self.press_command(keys))

    def scroll_commands(self, dx: int = 0, dy: int = 0) -> list[list[str]]:
        commands: list[list[str]] = []
        if dy:
            button = "0x04" if dy > 0 else "0x05"
            commands.extend([[self.binary or "ydotool", "click", button] for _ in range(abs(dy))])
        if dx:
            button = "0x06" if dx < 0 else "0x07"
            commands.extend([[self.binary or "ydotool", "click", button] for _ in range(abs(dx))])
        return commands

    def scroll_command(self, dx: int = 0, dy: int = 0) -> list[str]:
        commands = self.scroll_commands(dx, dy)
        return commands[0] if commands else [self.binary or "ydotool"]

    def scroll(self, dx: int = 0, dy: int = 0) -> None:
        for command in self.scroll_commands(dx, dy):
            self.run(command)

    def swipe_commands(self, dx: int = 0, dy: int = 0) -> list[list[str]]:
        return self.scroll_commands(dx, dy)

    def swipe_command(self, dx: int = 0, dy: int = 0) -> list[str]:
        return self.scroll_command(dx, dy)

    def swipe(self, dx: int = 0, dy: int = 0) -> None:
        for command in self.swipe_commands(dx, dy):
            self.run(command)

    def run(self, command: list[str]) -> None:
        subprocess.run(command, check=True, stderr=subprocess.PIPE)


@dataclass(frozen=True)
class XdotoolInputBackend(YdotoolInputBackend):
    binary: str | None = "xdotool"

    @classmethod
    def auto(cls) -> "XdotoolInputBackend":
        return cls(binary=shutil.which("xdotool"))

    def ready(self) -> Readiness:
        if not self.binary:
            return Readiness(False, "xdotool binary was not found")
        return Readiness(True, "xdotool binary is available")

    def click_commands(self, x: int, y: int) -> list[list[str]]:
        return [
            [self.binary or "xdotool", "mousemove", str(x), str(y)],
            [self.binary or "xdotool", "click", "1"],
        ]

    def move_commands(self, x: int, y: int) -> list[list[str]]:
        return [[self.binary or "xdotool", "mousemove", str(x), str(y)]]

    def drag_commands(self, from_x: int, from_y: int, to_x: int, to_y: int) -> list[list[str]]:
        return [
            [self.binary or "xdotool", "mousemove", str(from_x), str(from_y)],
            [self.binary or "xdotool", "mousedown", "1"],
            [self.binary or "xdotool", "mousemove", str(to_x), str(to_y)],
            [self.binary or "xdotool", "mouseup", "1"],
        ]

    def type_command(self, text: str) -> list[str]:
        return [self.binary or "xdotool", "type", "--clearmodifiers", text]

    def scroll_commands(self, dx: int = 0, dy: int = 0) -> list[list[str]]:
        commands: list[list[str]] = []
        if dy:
            button = "4" if dy > 0 else "5"
            commands.extend([[self.binary or "xdotool", "click", button] for _ in range(abs(dy))])
        if dx:
            button = "6" if dx < 0 else "7"
            commands.extend([[self.binary or "xdotool", "click", button] for _ in range(abs(dx))])
        return commands

    def scroll_command(self, dx: int = 0, dy: int = 0) -> list[str]:
        commands = self.scroll_commands(dx, dy)
        return commands[0] if commands else [self.binary or "xdotool"]


REMOTE_DESKTOP_INTERFACE = "org.freedesktop.portal.RemoteDesktop"
SCREEN_CAST_INTERFACE = "org.freedesktop.portal.ScreenCast"
KEYBOARD_DEVICE = 1
POINTER_DEVICE = 2
MONITOR_SOURCE = 1
PERSIST_UNTIL_REVOKED = 2
LEFT_BUTTON = 272
KEYSYM_MAP = {
    "ctrl": 65507,
    "alt": 65513,
    "shift": 65505,
    "super": 65515,
    "enter": 65293,
    "esc": 65307,
    "tab": 65289,
}


class PortalInputUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class PortalSession:
    handle: str
    stream_id: int | None = None
    restore_token: str | None = None


@dataclass(frozen=True)
class PortalTokenStore:
    path: Path | None = None

    @property
    def resolved_path(self) -> Path:
        return self.path or (default_state_dir() / "gnome-input.json")

    def load(self) -> str | None:
        path = self.resolved_path
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        token = data.get("restore_token")
        return str(token) if token else None

    def save(self, restore_token: str) -> None:
        path = self.resolved_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"restore_token": restore_token}, sort_keys=True), encoding="utf-8")

    def status(self) -> dict[str, object]:
        return {"configured": self.load() is not None, "path": str(self.resolved_path)}


class GioPortalRequestRunner:
    def __init__(self, timeout_seconds: int = 30):
        try:
            import gi  # type: ignore

            gi.require_version("GLib", "2.0")
            gi.require_version("Gio", "2.0")
            from gi.repository import GLib, Gio  # type: ignore
        except Exception as exc:  # pragma: no cover - depends on logged-in desktop.
            raise PortalInputUnavailable(f"gi.repository Gio is required for xdg-desktop-portal: {exc}") from exc
        self.GLib = GLib
        self.Gio = Gio
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        if not self.bus:
            raise PortalInputUnavailable("Could not connect to the session bus")
        self.timeout_seconds = timeout_seconds

    def _sender_path_fragment(self) -> str:
        return self.bus.get_unique_name()[1:].replace(".", "_")

    def _variant_value(self, value: object):
        if isinstance(value, bool):
            return self.GLib.Variant("b", value)
        if isinstance(value, int):
            return self.GLib.Variant("u", value)
        if isinstance(value, str):
            return self.GLib.Variant("s", value)
        return value

    def _variant_args(self, signature: str, args: tuple):
        converted = []
        for arg in args:
            if isinstance(arg, dict):
                converted.append({key: self._variant_value(value) for key, value in arg.items()})
            else:
                converted.append(arg)
        return self.GLib.Variant(signature, tuple(converted))

    def _unpack(self, value: object) -> object:
        if hasattr(value, "unpack"):
            return self._unpack(value.unpack())
        if isinstance(value, dict):
            return {key: self._unpack(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return type(value)(self._unpack(item) for item in value)
        return value

    def request(self, interface: str, method: str, signature: str, args: tuple):
        options_index = next((index for index, arg in enumerate(args) if isinstance(arg, dict)), None)
        if options_index is None:
            raise PortalInputUnavailable(f"{method} does not expose a portal options dictionary")

        token = "peekaboo_" + uuid.uuid4().hex
        mutable_args = list(args)
        options = dict(mutable_args[options_index])
        options["handle_token"] = token
        mutable_args[options_index] = options
        request_path = f"/org/freedesktop/portal/desktop/request/{self._sender_path_fragment()}/{token}"

        loop = self.GLib.MainLoop()
        result: dict[str, object] = {}
        error_message: str | None = None

        def on_signal(connection, sender_name, object_path, interface_name, signal_name, parameters, user_data):
            nonlocal result, error_message
            if object_path != request_path:
                return
            try:
                response, response_results = parameters.unpack()
                if response == 0:
                    result = self._unpack(response_results)  # type: ignore[assignment]
                elif response == 1:
                    error_message = "Portal request was cancelled"
                else:
                    error_message = f"Portal request failed with response code {response}"
            except Exception as exc:  # noqa: BLE001
                error_message = f"Could not parse portal response: {exc}"
            finally:
                loop.quit()

        sub_id = self.bus.signal_subscribe(
            "org.freedesktop.portal.Desktop",
            "org.freedesktop.portal.Request",
            "Response",
            request_path,
            None,
            self.Gio.DBusSignalFlags.NONE,
            on_signal,
            None,
        )

        try:
            self.bus.call_sync(
                "org.freedesktop.portal.Desktop",
                "/org/freedesktop/portal/desktop",
                interface,
                method,
                self._variant_args(signature, tuple(mutable_args)),
                None,
                self.Gio.DBusCallFlags.NONE,
                -1,
                None,
            )
        except Exception as exc:
            self.bus.signal_unsubscribe(sub_id)
            raise PortalInputUnavailable(f"Portal {method} call failed: {exc}") from exc

        def on_timeout():
            nonlocal error_message
            error_message = "Portal request timed out"
            loop.quit()
            return False

        timeout_id = self.GLib.timeout_add_seconds(self.timeout_seconds, on_timeout)
        loop.run()
        self.bus.signal_unsubscribe(sub_id)
        if timeout_id > 0:
            self.GLib.source_remove(timeout_id)
        if error_message:
            raise PortalInputUnavailable(error_message)
        return result

    def call(self, interface: str, method: str, signature: str, args: tuple) -> None:
        try:
            self.bus.call_sync(
                "org.freedesktop.portal.Desktop",
                "/org/freedesktop/portal/desktop",
                interface,
                method,
                self._variant_args(signature, args),
                None,
                self.Gio.DBusCallFlags.NONE,
                -1,
                None,
            )
        except Exception as exc:
            raise PortalInputUnavailable(f"Portal {method} call failed: {exc}") from exc


@dataclass(frozen=True)
class RemoteDesktopPortalClient:
    runner: object

    @classmethod
    def auto(cls) -> "RemoteDesktopPortalClient":
        return cls(GioPortalRequestRunner())

    def setup_session(self) -> PortalSession:
        session = self._create_session()
        self.runner.request(
            REMOTE_DESKTOP_INTERFACE,
            "SelectDevices",
            "(oa{sv})",
            (session.handle, {"types": KEYBOARD_DEVICE | POINTER_DEVICE, "persist_mode": PERSIST_UNTIL_REVOKED}),
        )
        self.runner.request(SCREEN_CAST_INTERFACE, "SelectSources", "(oa{sv})", (session.handle, {"types": MONITOR_SOURCE, "multiple": False}))
        start = self.runner.request(REMOTE_DESKTOP_INTERFACE, "Start", "(osa{sv})", (session.handle, "", {}))
        return PortalSession(
            handle=session.handle,
            stream_id=_first_stream_id(start.get("streams")),
            restore_token=_string_or_none(start.get("restore_token")),
        )

    def start_restored_session(self, restore_token: str, require_stream: bool = False) -> PortalSession:
        session = self._create_session()
        self.runner.request(
            REMOTE_DESKTOP_INTERFACE,
            "SelectDevices",
            "(oa{sv})",
            (session.handle, {"types": KEYBOARD_DEVICE | POINTER_DEVICE, "restore_token": restore_token}),
        )
        if require_stream:
            self.runner.request(SCREEN_CAST_INTERFACE, "SelectSources", "(oa{sv})", (session.handle, {"types": MONITOR_SOURCE, "multiple": False}))
        start = self.runner.request(REMOTE_DESKTOP_INTERFACE, "Start", "(osa{sv})", (session.handle, "", {}))
        stream_id = _first_stream_id(start.get("streams"))
        if require_stream and stream_id is None:
            raise PortalInputUnavailable("Restored remote-desktop session did not return a screen stream")
        return PortalSession(handle=session.handle, stream_id=stream_id, restore_token=_string_or_none(start.get("restore_token")))

    def _create_session(self) -> PortalSession:
        created = self.runner.request(
            REMOTE_DESKTOP_INTERFACE,
            "CreateSession",
            "(a{sv})",
            ({"session_handle_token": "peekaboo_session_" + uuid.uuid4().hex},),
        )
        handle = _string_or_none(created.get("session_handle"))
        if not handle:
            raise PortalInputUnavailable("Portal did not return a remote-desktop session handle")
        return PortalSession(handle=handle)

    def notify_pointer_motion_absolute(self, session: PortalSession, x: float, y: float) -> None:
        if session.stream_id is None:
            raise PortalInputUnavailable("Absolute pointer input requires a screen stream")
        self.runner.call(REMOTE_DESKTOP_INTERFACE, "NotifyPointerMotionAbsolute", "(oa{sv}udd)", (session.handle, {}, session.stream_id, x, y))

    def notify_pointer_button(self, session: PortalSession, button: int, pressed: bool) -> None:
        self.runner.call(REMOTE_DESKTOP_INTERFACE, "NotifyPointerButton", "(oa{sv}iu)", (session.handle, {}, button, 1 if pressed else 0))

    def notify_keyboard_keysym(self, session: PortalSession, keysym: int, pressed: bool) -> None:
        self.runner.call(REMOTE_DESKTOP_INTERFACE, "NotifyKeyboardKeysym", "(oa{sv}iu)", (session.handle, {}, keysym, 1 if pressed else 0))

    def notify_pointer_axis_discrete(self, session: PortalSession, axis: int, steps: int) -> None:
        self.runner.call(REMOTE_DESKTOP_INTERFACE, "NotifyPointerAxisDiscrete", "(oa{sv}ui)", (session.handle, {}, axis, steps))


def _string_or_none(value: object) -> str | None:
    return str(value) if value else None


def _first_stream_id(streams: object) -> int | None:
    if not streams:
        return None
    if not isinstance(streams, (list, tuple)):
        return None
    first = streams[0]
    if isinstance(first, (list, tuple)) and first:
        return int(first[0])
    return None


def _keysym_for_key(key: str) -> int:
    normalized = KEY_NAMES.get(key.lower(), key.lower())
    if normalized in KEYSYM_MAP:
        return KEYSYM_MAP[normalized]
    if len(normalized) == 1:
        return ord(normalized)
    raise ValueError(f"Unknown key: {key!r}")


@dataclass(frozen=True)
class GnomeRemoteDesktopBackend:
    portal: object | None = None
    token_store: PortalTokenStore = PortalTokenStore()

    @classmethod
    def auto(cls) -> "GnomeRemoteDesktopBackend":
        return cls()

    def _portal(self) -> object:
        return self.portal or RemoteDesktopPortalClient.auto()

    def ready(self) -> Readiness:
        from peekaboo_linux.platform import detect_desktop, detect_session_type
        if detect_desktop() != "gnome":
            return Readiness(False, "Not on GNOME")
        if detect_session_type() != "wayland":
            return Readiness(False, "Not on Wayland")
        if not self.token_store.load():
            return Readiness(False, "Run `peekaboo permissions setup gnome-input` before using the GNOME portal input backend")
        return Readiness(True, "gnome-remote-desktop restore token is configured")

    def setup(self) -> dict[str, object]:
        session = self._portal().setup_session()
        if not session.restore_token:
            raise PortalInputUnavailable("Portal setup completed without a restore token")
        self.token_store.save(session.restore_token)
        return {"backend": "gnome-remote-desktop", "restore_token": "configured", "stream_id": session.stream_id}

    def _session(self, require_stream: bool) -> PortalSession:
        restore_token = self.token_store.load()
        if not restore_token:
            raise PortalInputUnavailable("GNOME portal input restore token is not configured")
        session = self._portal().start_restored_session(restore_token, require_stream=require_stream)
        if session.restore_token:
            self.token_store.save(session.restore_token)
        return session

    def click(self, x: int, y: int) -> None:
        portal = self._portal()
        session = self._session(require_stream=True)
        portal.notify_pointer_motion_absolute(session, float(x), float(y))
        portal.notify_pointer_button(session, LEFT_BUTTON, True)
        portal.notify_pointer_button(session, LEFT_BUTTON, False)

    def move(self, x: int, y: int) -> None:
        portal = self._portal()
        session = self._session(require_stream=True)
        portal.notify_pointer_motion_absolute(session, float(x), float(y))

    def drag(self, from_x: int, from_y: int, to_x: int, to_y: int) -> None:
        portal = self._portal()
        session = self._session(require_stream=True)
        portal.notify_pointer_motion_absolute(session, float(from_x), float(from_y))
        portal.notify_pointer_button(session, LEFT_BUTTON, True)
        portal.notify_pointer_motion_absolute(session, float(to_x), float(to_y))
        portal.notify_pointer_button(session, LEFT_BUTTON, False)

    def type(self, text: str) -> None:
        portal = self._portal()
        session = self._session(require_stream=False)
        for char in text:
            keysym = ord(char)
            portal.notify_keyboard_keysym(session, keysym, True)
            portal.notify_keyboard_keysym(session, keysym, False)

    def hotkey(self, keys: list[str]) -> None:
        portal = self._portal()
        session = self._session(require_stream=False)
        syms = [_keysym_for_key(key) for key in keys]
        for sym in syms:
            portal.notify_keyboard_keysym(session, sym, True)
        for sym in reversed(syms):
            portal.notify_keyboard_keysym(session, sym, False)

    def press(self, keys: list[str]) -> None:
        self.hotkey(keys)

    def scroll(self, dx: int = 0, dy: int = 0) -> None:
        portal = self._portal()
        session = self._session(require_stream=False)
        if dy:
            portal.notify_pointer_axis_discrete(session, 0, int(dy))
        if dx:
            portal.notify_pointer_axis_discrete(session, 1, int(dx))

    def swipe(self, dx: int = 0, dy: int = 0) -> None:
        self.scroll(dx, dy)


@dataclass(frozen=True)
class HybridInputBackend:
    primary: GnomeRemoteDesktopBackend
    fallback: YdotoolInputBackend

    def ready(self) -> Readiness:
        primary = self.primary.ready()
        if primary.ok:
            return primary
        fallback = self.fallback.ready()
        if fallback.ok:
            return Readiness(True, f"{primary.message}; falling back to ydotool")
        return Readiness(False, f"{primary.message}; {fallback.message}")

    def _run(self, method: str, *args) -> None:
        if self.primary.ready().ok:
            try:
                getattr(self.primary, method)(*args)
                return
            except PortalInputUnavailable:
                pass
        if self.fallback.ready().ok:
            getattr(self.fallback, method)(*args)
            return
        raise PortalInputUnavailable(self.ready().message)

    def click(self, x: int, y: int) -> None:
        self._run("click", x, y)

    def move(self, x: int, y: int) -> None:
        self._run("move", x, y)

    def drag(self, from_x: int, from_y: int, to_x: int, to_y: int) -> None:
        self._run("drag", from_x, from_y, to_x, to_y)

    def type(self, text: str) -> None:
        self._run("type", text)

    def hotkey(self, keys: list[str]) -> None:
        self._run("hotkey", keys)

    def press(self, keys: list[str]) -> None:
        self._run("press", keys)

    def scroll(self, dx: int = 0, dy: int = 0) -> None:
        self._run("scroll", dx, dy)

    def swipe(self, dx: int = 0, dy: int = 0) -> None:
        self._run("swipe", dx, dy)


@dataclass(frozen=True)
class InputManager:
    @classmethod
    def auto(cls) -> object:
        from peekaboo_linux.platform import detect_desktop, detect_session_type
        if detect_desktop() == "gnome" and detect_session_type() == "wayland":
            return HybridInputBackend(primary=GnomeRemoteDesktopBackend.auto(), fallback=YdotoolInputBackend.auto())
        ydotool = YdotoolInputBackend.auto()
        if ydotool.ready().ok:
            return ydotool
        return XdotoolInputBackend.auto()
