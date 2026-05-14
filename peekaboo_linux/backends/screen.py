from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass

from peekaboo_linux.models import Bounds, ScreenInfo
from peekaboo_linux.platform import detect_session_type


def parse_cosmic_randr(output: str) -> list[ScreenInfo]:
    screens: list[ScreenInfo] = []
    current_id: str | None = None
    current_name: str | None = None
    position: tuple[int, int] | None = None
    size: tuple[int, int] | None = None

    def flush() -> None:
        if current_id and current_name and position and size:
            screens.append(ScreenInfo(current_id, current_name, Bounds(position[0], position[1], size[0], size[1])))

    for raw_line in output.splitlines():
        line = raw_line.strip()
        header = re.match(r'^([A-Za-z0-9-]+)\s+"([^"]+)"', line)
        if header:
            flush()
            current_id = header.group(1)
            current_name = header.group(2)
            position = None
            size = None
            continue
        if line.startswith("position:"):
            x_str, y_str = line.split(":", 1)[1].strip().split(",", 1)
            position = (int(x_str), int(y_str))
        elif line.startswith("mode:"):
            match = re.search(r"(\d+)x(\d+)", line)
            if match:
                size = (int(match.group(1)), int(match.group(2)))
    flush()
    return screens


@dataclass(frozen=True)
class CosmicRandrScreenBackend:
    binary: str = "cosmic-randr"

    @classmethod
    def auto(cls) -> "CosmicRandrScreenBackend | None":
        binary = shutil.which("cosmic-randr")
        return cls(binary=binary) if binary else None

    def list_screens(self) -> list[ScreenInfo]:
        completed = subprocess.run([self.binary, "list"], check=True, capture_output=True, text=True)
        return parse_cosmic_randr(completed.stdout)


def parse_xrandr(output: str) -> list[ScreenInfo]:
    screens: list[ScreenInfo] = []
    for line in output.splitlines():
        parts = line.split()
        if len(parts) < 3 or parts[1] != "connected":
            continue
        match = re.search(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", line)
        if not match:
            continue
        width, height, x, y = (int(value) for value in match.groups())
        name = parts[0]
        screens.append(ScreenInfo(id=name, name=name, bounds=Bounds(x, y, width, height)))
    return screens


@dataclass(frozen=True)
class XRandrScreenBackend:
    binary: str = "xrandr"

    @classmethod
    def auto(cls) -> "XRandrScreenBackend | None":
        binary = shutil.which("xrandr")
        return cls(binary=binary) if binary else None

    def list_screens(self) -> list[ScreenInfo]:
        completed = subprocess.run([self.binary, "--query"], check=True, capture_output=True, text=True)
        return parse_xrandr(completed.stdout)


@dataclass(frozen=True)
class ScreenManager:
    backends: list[object]

    @classmethod
    def auto(cls) -> "ScreenManager":
        backends: list[object] = []
        if detect_session_type() == "x11":
            xrandr = XRandrScreenBackend.auto()
            if xrandr:
                backends.append(xrandr)
        cosmic = CosmicRandrScreenBackend.auto()
        if cosmic:
            backends.append(cosmic)
        return cls(backends)

    def list_screens(self) -> list[ScreenInfo]:
        errors: list[str] = []
        for backend in self.backends:
            try:
                return backend.list_screens()
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{backend.__class__.__name__}: {exc}")
        if errors:
            raise RuntimeError("; ".join(errors))
        return []
