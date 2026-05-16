from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from peekaboo_linux.models import Bounds, CaptureResult
from peekaboo_linux.platform import detect_desktop, detect_session_type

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
        subprocess.run(command, check=True, stderr=subprocess.PIPE)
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
        raise CaptureError("xdg-desktop-portal command_for is not supported; use capture()")

    def capture(self, path: str, area: Bounds | None = None, mode: str = "screen", window_id: str | None = None) -> CaptureResult:
        try:
            import gi  # type: ignore
            gi.require_version('GLib', '2.0')
            gi.require_version('Gio', '2.0')
            from gi.repository import GLib, Gio  # type: ignore
        except Exception as exc:
            raise CaptureError(f"gi.repository is required for xdg-desktop-portal: {exc}") from exc

        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        if not bus:
            raise CaptureError("Could not connect to session bus")

        import uuid
        token = "peekaboo_" + uuid.uuid4().hex
        sender = bus.get_unique_name()[1:].replace('.', '_')
        request_path = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"

        loop = GLib.MainLoop()
        result_uri = None
        error_msg = None

        def on_signal(connection, sender_name, object_path, interface_name, signal_name, parameters, user_data):
            nonlocal result_uri, error_msg
            if object_path == request_path and interface_name == 'org.freedesktop.portal.Request' and signal_name == 'Response':
                try:
                    response, results = parameters.unpack()
                    if response == 0:
                        result_uri = results.get('uri')
                    elif response == 1:
                        error_msg = "User cancelled the screenshot"
                    else:
                        error_msg = f"Portal returned error code {response}"
                except Exception as e:
                    error_msg = f"Failed to parse portal response: {e}"
                finally:
                    loop.quit()

        sub_id = bus.signal_subscribe(
            "org.freedesktop.portal.Desktop",
            "org.freedesktop.portal.Request",
            "Response",
            request_path,
            None,
            Gio.DBusSignalFlags.NONE,
            on_signal,
            None
        )

        options_dict = {
            'handle_token': GLib.Variant('s', token),
            'interactive': GLib.Variant('b', False)
        }

        try:
            bus.call_sync(
                "org.freedesktop.portal.Desktop",
                "/org/freedesktop/portal/desktop",
                "org.freedesktop.portal.Screenshot",
                "Screenshot",
                GLib.Variant('(sa{sv})', ("", options_dict)),
                None,
                Gio.DBusCallFlags.NONE,
                -1,
                None
            )
        except Exception as e:
            bus.signal_unsubscribe(sub_id)
            raise CaptureError(f"Portal call failed: {e}") from e

        def on_timeout():
            nonlocal error_msg
            error_msg = "Portal request timed out"
            loop.quit()
            return False

        timeout_id = GLib.timeout_add_seconds(15, on_timeout)
        loop.run()
        
        bus.signal_unsubscribe(sub_id)
        if timeout_id > 0:
            GLib.source_remove(timeout_id)

        if error_msg:
            raise CaptureError(error_msg)
        if not result_uri:
            raise CaptureError("Portal did not return a URI")

        from urllib.parse import unquote
        if result_uri.startswith("file://"):
            actual_path = unquote(result_uri[7:])
            import shutil
            shutil.copy2(actual_path, path)
        else:
            raise CaptureError(f"Unsupported URI format: {result_uri}")

        return CaptureResult(path=path, backend=self.name, mode=mode)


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
        session_type = detect_session_type()
        desktop = detect_desktop()
        if session_type == "x11":
            backends.append(X11CaptureBackend())
        if desktop == "gnome" and session_type == "wayland":
            backends.append(XdgPortalBackend())
            return cls(backends)
        if desktop == "cosmic" and shutil.which("cosmic-screenshot"):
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
