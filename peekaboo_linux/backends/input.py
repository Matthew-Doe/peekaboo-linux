from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass


KEY_CODES = {
    "ctrl": 29,
    "control": 29,
    "alt": 56,
    "shift": 42,
    "super": 125,
    "meta": 125,
    "enter": 28,
    "return": 28,
    "esc": 1,
    "escape": 1,
    "tab": 15,
    "t": 20,
    "l": 38,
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

    def click_command(self, x: int, y: int) -> list[str]:
        return [self.binary or "ydotool", "mousemove", "--absolute", str(x), str(y), "click", "0xC0"]

    def type_command(self, text: str) -> list[str]:
        return [self.binary or "ydotool", "type", text]

    def hotkey_command(self, keys: list[str]) -> list[str]:
        codes = [KEY_CODES[key.lower()] for key in keys]
        down = [f"{code}:1" for code in codes]
        up = [f"{code}:0" for code in reversed(codes)]
        return [self.binary or "ydotool", "key", *down, *up]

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
