from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from peekaboo_linux.models import Bounds, CaptureResult
from peekaboo_linux.platform import detect_session_type

try:
    from mss import mss
    from mss.tools import to_png
except Exception:  # pragma: no cover - optional runtime dependency.
    mss = None  # type: ignore[assignment]
    to_png = None  # type: ignore[assignment]


class CaptureError(RuntimeError):
    pass


@dataclass(frozen=True)
class CaptureBackend:
    name: str
    binary: str | None = None

    def command_for(self, path: str, area: Bounds | None = None) -> list[str]:
        raise NotImplementedError

    def capture(self, path: str, area: Bounds | None = None, mode: str = "screen", window_id: str | None = None) -> CaptureResult:
        command = self.command_for(path, area)
        subprocess.run(command, check=True)
        return CaptureResult(path=path, backend=self.name, mode=mode)


@dataclass(frozen=True)
class GrimBackend(CaptureBackend):
    name: str = "grim"
    binary: str = "grim"

    def command_for(self, path: str, area: Bounds | None = None) -> list[str]:
        command = [self.binary]
        if area:
            command += ["-g", f"{area.x},{area.y} {area.width}x{area.height}"]
        command.append(path)
        return command


@dataclass(frozen=True)
class CosmicScreenshotBackend(CaptureBackend):
    name: str = "cosmic-screenshot"
    binary: str = "cosmic-screenshot"

    def command_for(self, path: str, area: Bounds | None = None) -> list[str]:
        if area:
            raise CaptureError("cosmic-screenshot area capture is not supported")
        if path == "-":
            raise CaptureError("cosmic-screenshot cannot write screenshots to stdout")
        return [self.binary, "--interactive=false", "--notify=false", "--save-dir", str(Path(path).parent)]

    def capture(self, path: str, area: Bounds | None = None, mode: str = "screen", window_id: str | None = None) -> CaptureResult:
        directory = Path(path).parent
        before = {candidate for candidate in directory.glob("*.png")}
        subprocess.run(self.command_for(path, area), check=True, stdout=subprocess.DEVNULL)
        after = sorted(
            (candidate for candidate in directory.glob("*.png") if candidate not in before),
            key=lambda candidate: candidate.stat().st_mtime,
            reverse=True,
        )
        if not after:
            raise CaptureError("cosmic-screenshot did not create a PNG file")
        after[0].replace(path)
        return CaptureResult(path=path, backend=self.name, mode=mode)


@dataclass(frozen=True)
class XdgPortalBackend(CaptureBackend):
    name: str = "xdg-desktop-portal"
    binary: str | None = None

    def command_for(self, path: str, area: Bounds | None = None) -> list[str]:
        raise CaptureError("xdg-desktop-portal capture is not implemented in this MVP")


@dataclass(frozen=True)
class X11CaptureBackend(CaptureBackend):
    name: str = "x11"
    binary: str | None = None

    def command_for(self, path: str, area: Bounds | None = None) -> list[str]:
        raise CaptureError("x11 capture uses the mss Python API")

    def capture(self, path: str, area: Bounds | None = None, mode: str = "screen", window_id: str | None = None) -> CaptureResult:
        if mss is None or to_png is None:
            raise CaptureError("mss is required for X11 capture")
        monitor: dict[str, int] | int
        if area:
            monitor = {"left": area.x, "top": area.y, "width": area.width, "height": area.height}
            mode = "area" if mode == "screen" else mode
        else:
            monitor = 1
        with mss() as screen_capture:  # type: ignore[operator]
            pixels: Any = screen_capture.grab(monitor)
            size = getattr(pixels, "size", None)
            Path(path).write_bytes(to_png(pixels, size))  # type: ignore[misc]
        return CaptureResult(path=path, backend=self.name, mode=mode)


@dataclass(frozen=True)
class CaptureManager:
    backends: list[CaptureBackend]

    @classmethod
    def auto(cls) -> "CaptureManager":
        backends: list[CaptureBackend] = []
        if detect_session_type() == "x11":
            backends.append(X11CaptureBackend())
        desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
        if "cosmic" in desktop and shutil.which("cosmic-screenshot"):
            backends.append(CosmicScreenshotBackend(binary=shutil.which("cosmic-screenshot") or "cosmic-screenshot"))
        if shutil.which("grim"):
            backends.append(GrimBackend(binary=shutil.which("grim") or "grim"))
        backends.append(XdgPortalBackend())
        return cls(backends)

    def capture(self, path: str, area: Bounds | None = None, mode: str = "screen", window_id: str | None = None) -> CaptureResult:
        errors: list[str] = []
        for backend in self.backends:
            if path == "-" and backend.name == "cosmic-screenshot":
                continue
            try:
                return backend.capture(path, area, mode, window_id)
            except Exception as exc:  # noqa: BLE001 - preserve fallback context.
                errors.append(f"{backend.name}: {exc}")
        raise CaptureError("; ".join(errors) or "no screenshot backends available")
