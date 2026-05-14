from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass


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


@dataclass(frozen=True)
class YdotoolInputBackend:
    binary: str | None = "ydotool"

    @classmethod
    def auto(cls) -> "YdotoolInputBackend":
        return cls(binary=shutil.which("ydotool"))

    def ready(self) -> Readiness:
        if not self.binary:
            return Readiness(False, "ydotool binary was not found")
        return Readiness(True, "ydotool binary is available")

    def click_commands(self, x: int, y: int) -> list[list[str]]:
        return [
            [self.binary or "ydotool", "mousemove", "--absolute", str(x), str(y)],
            [self.binary or "ydotool", "click", "1"],
        ]

    def click(self, x: int, y: int) -> None:
        for command in self.click_commands(x, y):
            subprocess.run(command, check=True)

    def type_command(self, text: str) -> list[str]:
        return [self.binary or "ydotool", "type", text]

    def hotkey_command(self, keys: list[str]) -> list[str]:
        known_keys = set(KEY_NAMES) | set("abcdefghijklmnopqrstuvwxyz0123456789")
        normalized = []
        for key in keys:
            k = KEY_NAMES.get(key.lower(), key.lower())
            if k not in known_keys:
                raise ValueError(f"Unknown key: {key!r}")
            normalized.append(k)
        return [self.binary or "ydotool", "key", "+".join(normalized)]

    def scroll_command(self, dx: int = 0, dy: int = 0) -> list[str]:
        clicks: list[str] = []
        if dy:
            button = "0x04" if dy > 0 else "0x05"
            clicks.extend(["click", button] * abs(dy))
        if dx:
            button = "0x06" if dx < 0 else "0x07"
            clicks.extend(["click", button] * abs(dx))
        return [self.binary or "ydotool", *clicks]

    def run(self, command: list[str]) -> None:
        subprocess.run(command, check=True)
