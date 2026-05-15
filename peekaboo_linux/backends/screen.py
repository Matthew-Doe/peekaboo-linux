from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
from dataclasses import dataclass

from peekaboo_linux.models import Bounds, ScreenInfo
from peekaboo_linux.platform import detect_desktop, detect_session_type


ANSI_ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def parse_cosmic_randr(output: str) -> list[ScreenInfo]:
    screens: list[ScreenInfo] = []
    current_id: str | None = None
    current_name: str | None = None
    position: tuple[int, int] | None = None
    size: tuple[int, int] | None = None
    scale = 1.0

    def flush() -> None:
        if current_id and current_name and position and size:
            screens.append(ScreenInfo(current_id, current_name, Bounds(position[0], position[1], size[0], size[1]), scale=scale))

    for raw_line in output.splitlines():
        line = ANSI_ESCAPE.sub("", raw_line).strip()
        header = re.match(r'^([A-Za-z0-9-]+)\s+"([^"]+)"', line)
        if header:
            flush()
            current_id = header.group(1)
            current_name = header.group(2)
            position = None
            size = None
            scale = 1.0
            continue
        modern_header = re.match(r"^([A-Za-z0-9-]+)\s+\((enabled|disabled)\)", line)
        if modern_header:
            flush()
            current_id = modern_header.group(1)
            current_name = current_id
            position = None
            size = None
            scale = 1.0
            continue
        lower_line = line.lower()
        if lower_line.startswith("model:"):
            current_name = line.split(":", 1)[1].strip() or current_name
        elif lower_line.startswith("position:"):
            x_str, y_str = line.split(":", 1)[1].strip().split(",", 1)
            position = (int(x_str), int(y_str))
        elif lower_line.startswith("scale:"):
            match = re.search(r"(\d+(?:\.\d+)?)%", line)
            if match:
                scale = float(match.group(1)) / 100
        elif lower_line.startswith("mode:"):
            match = re.search(r"(\d+)x(\d+)", line)
            if match:
                size = (int(match.group(1)), int(match.group(2)))
        elif "(current)" in line:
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
class GdkScreenBackend:
    display_name: str | None = None

    @classmethod
    def auto(cls) -> "GdkScreenBackend | None":
        return cls() if importlib.util.find_spec("gi") is not None else None

    def _open_display(self):
        import gi  # type: ignore

        gi.require_version("Gdk", "4.0")
        from gi.repository import Gdk  # type: ignore

        names: list[str | None] = []
        if self.display_name:
            names.append(self.display_name)
        env_display = os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY")
        if env_display:
            names.append(env_display)
            runtime_dir = os.environ.get("XDG_RUNTIME_DIR")
            if runtime_dir and not os.path.isabs(env_display) and env_display.startswith("wayland-"):
                names.append(os.path.join(runtime_dir, env_display))
        names.append(None)

        for name in names:
            display = Gdk.Display.open(name) if name is not None else Gdk.Display.get_default() or Gdk.Display.open(None)
            if display:
                return display
        raise RuntimeError("GDK could not open a display")

    def list_screens(self) -> list[ScreenInfo]:
        display = self._open_display()
        monitors = display.get_monitors()
        screens: list[ScreenInfo] = []
        for index in range(monitors.get_n_items()):
            monitor = monitors.get_item(index)
            geometry = monitor.get_geometry()
            connector = monitor.get_connector() or f"monitor-{index + 1}"
            model = monitor.get_model() or connector
            screens.append(
                ScreenInfo(
                    id=connector,
                    name=model,
                    bounds=Bounds(geometry.x, geometry.y, geometry.width, geometry.height),
                    scale=float(monitor.get_scale_factor()),
                )
            )
        return screens


@dataclass(frozen=True)
class ScreenManager:
    backends: list[object]

    @classmethod
    def auto(cls) -> "ScreenManager":
        backends: list[object] = []
        session_type = detect_session_type()
        desktop = detect_desktop()
        if session_type == "x11":
            xrandr = XRandrScreenBackend.auto()
            if xrandr:
                backends.append(xrandr)
        if desktop == "cosmic" and (cosmic := CosmicRandrScreenBackend.auto()):
            backends.append(cosmic)
        gdk = GdkScreenBackend.auto()
        if gdk:
            backends.append(gdk)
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
