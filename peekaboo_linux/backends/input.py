from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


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
            subprocess.run(command, check=True)

    def move_commands(self, x: int, y: int) -> list[list[str]]:
        return [[self.binary or "ydotool", "mousemove", str(x), str(y)]]

    def move(self, x: int, y: int) -> None:
        for command in self.move_commands(x, y):
            subprocess.run(command, check=True)

    def drag_commands(self, from_x: int, from_y: int, to_x: int, to_y: int) -> list[list[str]]:
        return [
            [self.binary or "ydotool", "mousemove", str(from_x), str(from_y)],
            [self.binary or "ydotool", "click", "0x40"],
            [self.binary or "ydotool", "mousemove", str(to_x), str(to_y)],
            [self.binary or "ydotool", "click", "0x80"],
        ]

    def drag(self, from_x: int, from_y: int, to_x: int, to_y: int) -> None:
        for command in self.drag_commands(from_x, from_y, to_x, to_y):
            subprocess.run(command, check=True)

    def type_command(self, text: str) -> list[str]:
        return [self.binary or "ydotool", "type", text]

    def type(self, text: str) -> None:
        subprocess.run(self.type_command(text), check=True)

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
        subprocess.run(self.hotkey_command(keys), check=True)

    def press_command(self, keys: list[str]) -> list[str]:
        return self.hotkey_command(keys)

    def press(self, keys: list[str]) -> None:
        subprocess.run(self.press_command(keys), check=True)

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
            subprocess.run(command, check=True)

    def swipe_commands(self, dx: int = 0, dy: int = 0) -> list[list[str]]:
        return self.scroll_commands(dx, dy)

    def swipe_command(self, dx: int = 0, dy: int = 0) -> list[str]:
        return self.scroll_command(dx, dy)

    def swipe(self, dx: int = 0, dy: int = 0) -> None:
        for command in self.swipe_commands(dx, dy):
            subprocess.run(command, check=True)

    def run(self, command: list[str]) -> None:
        subprocess.run(command, check=True)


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


@dataclass(frozen=True)
class GnomeRemoteDesktopBackend:
    @classmethod
    def auto(cls) -> "GnomeRemoteDesktopBackend":
        return cls()

    def ready(self) -> Readiness:
        import os
        from peekaboo_linux.platform import detect_desktop, detect_session_type
        if detect_desktop() != "gnome":
            return Readiness(False, "Not on GNOME")
        if detect_session_type() != "wayland":
            return Readiness(False, "Not on Wayland")
        try:
            import gi  # type: ignore
            gi.require_version('Gio', '2.0')
            from gi.repository import Gio  # type: ignore
            bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            if not bus:
                return Readiness(False, "No session bus")
            return Readiness(True, "GNOME RemoteDesktop DBus is available")
        except Exception as e:
            return Readiness(False, str(e))

    def _call(self, session_path: str, method: str, signature: str, args: tuple) -> None:
        from gi.repository import Gio, GLib  # type: ignore
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call_sync("org.gnome.Mutter.RemoteDesktop", session_path, "org.gnome.Mutter.RemoteDesktop.Session", method, GLib.Variant(signature, args) if signature else None, None, Gio.DBusCallFlags.NONE, -1, None)

    def _with_session(self, func) -> None:
        from gi.repository import Gio  # type: ignore
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        ret = bus.call_sync("org.gnome.Mutter.RemoteDesktop", "/org/gnome/Mutter/RemoteDesktop", "org.gnome.Mutter.RemoteDesktop", "CreateSession", None, None, Gio.DBusCallFlags.NONE, -1, None)
        session_path = ret.unpack()[0]
        try:
            self._call(session_path, "Start", "", ())
            func(session_path)
        finally:
            try:
                self._call(session_path, "Stop", "", ())
            except Exception:
                pass

    def click(self, x: int, y: int) -> None:
        def do_click(session_path):
            import time
            self._call(session_path, "NotifyPointerMotionAbsolute", "(sdd)", ("", float(x), float(y)))
            time.sleep(0.05)
            self._call(session_path, "NotifyPointerButton", "(ib)", (272, True))
            time.sleep(0.05)
            self._call(session_path, "NotifyPointerButton", "(ib)", (272, False))
        self._with_session(do_click)

    def move(self, x: int, y: int) -> None:
        def do_move(session_path):
            self._call(session_path, "NotifyPointerMotionAbsolute", "(sdd)", ("", float(x), float(y)))
        self._with_session(do_move)

    def drag(self, from_x: int, from_y: int, to_x: int, to_y: int) -> None:
        def do_drag(session_path):
            import time
            self._call(session_path, "NotifyPointerMotionAbsolute", "(sdd)", ("", float(from_x), float(from_y)))
            time.sleep(0.05)
            self._call(session_path, "NotifyPointerButton", "(ib)", (272, True))
            time.sleep(0.05)
            self._call(session_path, "NotifyPointerMotionAbsolute", "(sdd)", ("", float(to_x), float(to_y)))
            time.sleep(0.05)
            self._call(session_path, "NotifyPointerButton", "(ib)", (272, False))
        self._with_session(do_drag)

    def type(self, text: str) -> None:
        def do_type(session_path):
            import time
            for char in text:
                keysym = ord(char)
                self._call(session_path, "NotifyKeyboardKeysym", "(ub)", (keysym, True))
                time.sleep(0.01)
                self._call(session_path, "NotifyKeyboardKeysym", "(ub)", (keysym, False))
                time.sleep(0.01)
        self._with_session(do_type)

    def hotkey(self, keys: list[str]) -> None:
        # Simplistic keysym mapping for MVP
        key_map = {"ctrl": 65507, "alt": 65513, "shift": 65505, "super": 65515, "enter": 65293, "esc": 65307, "tab": 65289}
        def do_hotkey(session_path):
            import time
            syms = []
            for k in keys:
                lower_k = KEY_NAMES.get(k.lower(), k.lower())
                syms.append(key_map.get(lower_k, ord(lower_k[0]) if len(lower_k) == 1 else 0))
            for sym in syms:
                if sym: self._call(session_path, "NotifyKeyboardKeysym", "(ub)", (sym, True))
            time.sleep(0.05)
            for sym in reversed(syms):
                if sym: self._call(session_path, "NotifyKeyboardKeysym", "(ub)", (sym, False))
        self._with_session(do_hotkey)

    def press(self, keys: list[str]) -> None:
        self.hotkey(keys)

    def scroll(self, dx: int = 0, dy: int = 0) -> None:
        def do_scroll(session_path):
            # flags: 0 = smooth, 1 = discrete
            self._call(session_path, "NotifyPointerAxis", "(ddu)", (float(dx), float(dy), 1))
        self._with_session(do_scroll)

    def swipe(self, dx: int = 0, dy: int = 0) -> None:
        self.scroll(dx, dy)


@dataclass(frozen=True)
class InputManager:
    @classmethod
    def auto(cls) -> object:
        from peekaboo_linux.platform import detect_desktop, detect_session_type
        if detect_desktop() == "gnome" and detect_session_type() == "wayland":
            gnome = GnomeRemoteDesktopBackend.auto()
            if gnome.ready().ok:
                return gnome
        ydotool = YdotoolInputBackend.auto()
        if ydotool.ready().ok:
            return ydotool
        return XdotoolInputBackend.auto()
