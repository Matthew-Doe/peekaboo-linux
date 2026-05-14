import subprocess
import shutil

from peekaboo_linux.backends.screen import CosmicRandrScreenBackend, ScreenManager, XRandrScreenBackend, parse_cosmic_randr, parse_xrandr


COSMIC_RANDR = """
eDP-1 "Built-in Display"
  enabled: true
  position: 0,0
  mode: 2880x1800@60
HDMI-A-1 "Dell U2720Q"
  enabled: true
  position: 2880,0
  mode: 3840x2160@60
"""


def test_parse_cosmic_randr_outputs():
    screens = parse_cosmic_randr(COSMIC_RANDR)

    assert [screen.name for screen in screens] == ["Built-in Display", "Dell U2720Q"]
    assert screens[1].bounds.to_dict() == {"x": 2880, "y": 0, "width": 3840, "height": 2160}


def test_cosmic_randr_backend_invokes_list(monkeypatch):
    calls = []

    def fake_run(command, check, capture_output, text):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, COSMIC_RANDR, "")

    monkeypatch.setattr(subprocess, "run", fake_run)

    screens = CosmicRandrScreenBackend(binary="/usr/bin/cosmic-randr").list_screens()

    assert calls == [["/usr/bin/cosmic-randr", "list"]]
    assert len(screens) == 2


def test_parse_xrandr_connected_outputs():
    screens = parse_xrandr("HDMI-1 connected primary 1920x1080+0+0\nDP-1 connected 1280x1024+1920+0\n")

    assert [screen.id for screen in screens] == ["HDMI-1", "DP-1"]
    assert screens[1].bounds.to_dict() == {"x": 1920, "y": 0, "width": 1280, "height": 1024}


def test_xrandr_backend_invokes_query(monkeypatch):
    calls = []

    def fake_run(command, check, capture_output, text):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, "HDMI-1 connected 1920x1080+0+0\n", "")

    monkeypatch.setattr(subprocess, "run", fake_run)

    screens = XRandrScreenBackend(binary="/usr/bin/xrandr").list_screens()

    assert calls == [["/usr/bin/xrandr", "--query"]]
    assert screens[0].name == "HDMI-1"


def test_screen_manager_auto_prefers_xrandr_on_x11(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}" if name == "xrandr" else None)

    manager = ScreenManager.auto()

    assert manager.backends[0].__class__ is XRandrScreenBackend
