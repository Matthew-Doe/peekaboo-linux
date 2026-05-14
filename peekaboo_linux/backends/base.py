from __future__ import annotations

from typing import Protocol

from peekaboo_linux.models import Bounds, CaptureResult, ScreenInfo


class CaptureService(Protocol):
    name: str

    def capture(self, path: str, area: Bounds | None = None) -> CaptureResult:
        raise NotImplementedError


class InputService(Protocol):
    def click(self, x: int, y: int) -> None:
        raise NotImplementedError

    def type_command(self, text: str) -> list[str]:
        raise NotImplementedError

    def hotkey_command(self, keys: list[str]) -> list[str]:
        raise NotImplementedError

    def scroll_command(self, dx: int = 0, dy: int = 0) -> list[str]:
        raise NotImplementedError


class AccessibilityService(Protocol):
    def snapshot(self) -> object:
        raise NotImplementedError


class ScreenService(Protocol):
    def list_screens(self) -> list[ScreenInfo]:
        raise NotImplementedError


class AppService(Protocol):
    def list_apps(self) -> list[object]:
        raise NotImplementedError


class WindowService(Protocol):
    def list_windows(self) -> list[object]:
        raise NotImplementedError
