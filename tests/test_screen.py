import subprocess

from peekaboo_linux.backends.screen import CosmicRandrScreenBackend, parse_cosmic_randr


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

