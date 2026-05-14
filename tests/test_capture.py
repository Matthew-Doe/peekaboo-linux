import shutil
import subprocess

from peekaboo_linux.backends.capture import CaptureManager, CosmicScreenshotBackend, GrimBackend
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

        def capture(self, path, area=None):
            calls.append(self.name)
            return path

    CaptureManager([CosmicScreenshotBackend(binary="/usr/bin/cosmic-screenshot"), FakeBackend("grim")]).capture("-")

    assert calls == ["grim"]
