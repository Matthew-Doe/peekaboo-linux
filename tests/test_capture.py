import shutil
import subprocess

from peekaboo_linux.backends.capture import CaptureManager, CosmicScreenshotBackend, GrimBackend, X11CaptureBackend
from peekaboo_linux.models import Bounds


def test_capture_auto_order_prefers_cosmic_on_cosmic(monkeypatch):
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "pop:COSMIC")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")

    manager = CaptureManager.auto()

    assert [backend.name for backend in manager.backends[:2]] == ["cosmic-screenshot", "grim"]


def test_capture_auto_order_uses_grim_when_not_cosmic(monkeypatch):
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "sway")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}" if name == "grim" else None)

    manager = CaptureManager.auto()

    assert [backend.name for backend in manager.backends] == ["grim", "xdg-desktop-portal"]


def test_capture_auto_order_uses_portal_on_gnome_even_when_grim_exists(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "GNOME")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}" if name == "grim" else None)

    manager = CaptureManager.auto()

    assert [backend.name for backend in manager.backends] == ["xdg-desktop-portal"]


def test_grim_screen_command_stdout():
    backend = GrimBackend(binary="/usr/bin/grim")

    assert backend.command_for(path="-") == ["/usr/bin/grim", "-"]


def test_grim_area_capture_crops_geometry():
    backend = GrimBackend(binary="/usr/bin/grim")

    assert backend.command_for(path="/tmp/cap.png", area=Bounds(1, 2, 30, 40)) == [
        "/usr/bin/grim",
        "-g",
        "1,2 30x40",
        "/tmp/cap.png",
    ]


def test_subprocess_capture_suppresses_helper_stderr(monkeypatch):
    calls = []
    backend = GrimBackend(binary="/usr/bin/grim")

    def fake_run(command, check, **kwargs):
        calls.append({"command": command, **kwargs})
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)

    backend.capture("/tmp/cap.png")

    assert calls == [{"command": ["/usr/bin/grim", "/tmp/cap.png"], "stderr": subprocess.PIPE}]


def test_x11_capture_records_requested_area(monkeypatch, tmp_path):
    calls = []

    class FakeMSS:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return None

        def grab(self, monitor):
            calls.append(monitor)
            return b"pixels"

    monkeypatch.setattr("peekaboo_linux.backends.capture.mss", lambda: FakeMSS())
    monkeypatch.setattr("peekaboo_linux.backends.capture.to_png", lambda pixels, size: b"png")

    target = tmp_path / "area.png"
    result = X11CaptureBackend().capture(str(target), area=Bounds(1, 2, 30, 40))

    assert result.to_dict() == {"path": str(target), "backend": "x11", "mode": "area"}
    assert calls == [{"left": 1, "top": 2, "width": 30, "height": 40}]
    assert target.read_bytes() == b"png"


def test_capture_manager_auto_uses_x11_backend_on_x11(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
    monkeypatch.setattr(shutil, "which", lambda name: None)

    manager = CaptureManager.auto()

    assert manager.backends[0].name == "x11"


def test_cosmic_screenshot_command_writes_path():
    backend = CosmicScreenshotBackend(binary="/usr/bin/cosmic-screenshot")

    assert backend.command_for(path="/tmp/cap.png") == [
        "/usr/bin/cosmic-screenshot",
        "--interactive=false",
        "--notify=false",
        "--save-dir",
        "/tmp",
    ]


def test_cosmic_screenshot_suppresses_helper_stdout(monkeypatch, tmp_path):
    target = tmp_path / "target.png"
    helper_output = tmp_path / "Screenshot.png"
    calls = []

    def fake_run(command, check, stdout=None):
        calls.append({"command": command, "stdout": stdout})
        helper_output.write_bytes(b"png")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = CosmicScreenshotBackend(binary="/usr/bin/cosmic-screenshot").capture(str(target))

    assert result.backend == "cosmic-screenshot"
    assert target.read_bytes() == b"png"
    assert calls[0]["stdout"] is subprocess.DEVNULL


def test_capture_manager_skips_cosmic_for_stdout(monkeypatch):
    calls = []

    class FakeBackend:
        def __init__(self, name):
            self.name = name

        def capture(self, path, area=None, mode="screen", window_id=None):
            calls.append(self.name)
            return path

    CaptureManager([CosmicScreenshotBackend(binary="/usr/bin/cosmic-screenshot"), FakeBackend("grim")]).capture("-")

    assert calls == ["grim"]
