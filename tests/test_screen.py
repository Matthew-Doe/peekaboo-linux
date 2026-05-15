import subprocess
import shutil

import peekaboo_linux.backends.screen as screen
from peekaboo_linux.backends.screen import GdkScreenBackend, CosmicRandrScreenBackend, ScreenManager, XRandrScreenBackend, parse_cosmic_randr, parse_xrandr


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


COSMIC_RANDR_STYLED = """
\x1b[1mDP-2\x1b[0m \x1b[1;32m(enabled)\x1b[0m\x1b[1;33m
  Make: \x1b[0mAcer Technologies\x1b[1;33m
  Model: \x1b[0mXZ322QU V3\x1b[1;33m
  Position: \x1b[0m0,0\x1b[1;33m
  Scale: \x1b[0m100%\x1b[1;33m

  Modes:\x1b[0m
    \x1b[35m2560x1440\x1b[0m @ \x1b[36m165.002 Hz\x1b[0m
    \x1b[35m2560x1440\x1b[0m @ \x1b[36m 59.951 Hz\x1b[0m\x1b[1;35m (current)\x1b[0m\x1b[1;32m (preferred)\x1b[0m
"""


def test_parse_cosmic_randr_outputs():
    screens = parse_cosmic_randr(COSMIC_RANDR)

    assert [screen.name for screen in screens] == ["Built-in Display", "Dell U2720Q"]
    assert screens[1].bounds.to_dict() == {"x": 2880, "y": 0, "width": 3840, "height": 2160}


def test_parse_cosmic_randr_styled_current_output():
    screens = parse_cosmic_randr(COSMIC_RANDR_STYLED)

    assert len(screens) == 1
    assert screens[0].id == "DP-2"
    assert screens[0].name == "XZ322QU V3"
    assert screens[0].bounds.to_dict() == {"x": 0, "y": 0, "width": 2560, "height": 1440}
    assert screens[0].scale == 1.0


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


def test_gdk_backend_lists_monitors(monkeypatch):
    class Geometry:
        x = 0
        y = 0
        width = 1920
        height = 1080

    class Monitor:
        def get_geometry(self):
            return Geometry()

        def get_connector(self):
            return "Meta-0"

        def get_model(self):
            return "MetaVirtualMonitor"

        def get_scale_factor(self):
            return 1

    class Monitors:
        def get_n_items(self):
            return 1

        def get_item(self, index):
            return Monitor()

    class Display:
        def get_monitors(self):
            return Monitors()

    monkeypatch.setattr(GdkScreenBackend, "_open_display", lambda self: Display())

    screens = GdkScreenBackend().list_screens()

    assert screens[0].to_dict() == {
        "id": "Meta-0",
        "name": "MetaVirtualMonitor",
        "bounds": {"x": 0, "y": 0, "width": 1920, "height": 1080},
        "scale": 1.0,
    }


def test_screen_manager_auto_prefers_xrandr_on_x11(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}" if name == "xrandr" else None)

    manager = ScreenManager.auto()

    assert manager.backends[0].__class__ is XRandrScreenBackend


def test_screen_manager_auto_uses_gdk_on_wayland(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setattr(screen.importlib.util, "find_spec", lambda name: object() if name == "gi" else None)

    manager = ScreenManager.auto()

    assert [backend.__class__ for backend in manager.backends] == [GdkScreenBackend]


def test_screen_manager_auto_uses_gdk_before_cosmic_randr_on_gnome(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "GNOME")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}" if name == "cosmic-randr" else None)
    monkeypatch.setattr(screen.importlib.util, "find_spec", lambda name: object() if name == "gi" else None)

    manager = ScreenManager.auto()

    assert [backend.__class__ for backend in manager.backends] == [GdkScreenBackend]
