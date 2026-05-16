import shutil
import subprocess
from pathlib import Path

import pytest

import peekaboo_linux.backends.input as input_backend
from peekaboo_linux.backends.input import XdotoolInputBackend, YdotoolInputBackend


def test_ydotool_click_command():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.click_commands(10, 20) == [
        ["/usr/bin/ydotool", "mousemove", "10", "20"],
        ["/usr/bin/ydotool", "click", "1"],
    ]


def test_ydotool_click_runs_move_then_click(monkeypatch):
    calls = []
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    def fake_run(command, check, **kwargs):
        calls.append(command)

    monkeypatch.setattr("subprocess.run", fake_run)

    backend.click(10, 20)

    assert calls == [
        ["/usr/bin/ydotool", "mousemove", "10", "20"],
        ["/usr/bin/ydotool", "click", "1"],
    ]


def test_ydotool_run_suppresses_helper_stderr(monkeypatch):
    calls = []
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    def fake_run(command, check, **kwargs):
        calls.append({"command": command, **kwargs})

    monkeypatch.setattr("subprocess.run", fake_run)

    backend.move(10, 20)

    assert calls == [{"command": ["/usr/bin/ydotool", "mousemove", "10", "20"], "stderr": subprocess.PIPE}]


def test_ydotool_type_command():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.type_command("hello") == ["/usr/bin/ydotool", "type", "hello"]


def test_ydotool_hotkey_command_uses_legacy_key_surface():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.hotkey_command(["ctrl", "alt", "t"]) == ["/usr/bin/ydotool", "key", "ctrl+alt+t"]


def test_ydotool_hotkey_supports_browser_address_shortcut():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.hotkey_command(["ctrl", "l"]) == ["/usr/bin/ydotool", "key", "ctrl+l"]


def test_ydotool_hotkey_normalizes_return_to_enter():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.hotkey_command(["return"]) == ["/usr/bin/ydotool", "key", "enter"]


def test_ydotool_hotkey_invalid_key_raises_error():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    with pytest.raises(ValueError, match="Unknown key: 'invalid'"):
        backend.hotkey_command(["ctrl", "invalid"])


def test_ydotool_scroll_command():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.scroll_commands(dx=0, dy=-3) == [
        ["/usr/bin/ydotool", "click", "0x05"],
        ["/usr/bin/ydotool", "click", "0x05"],
        ["/usr/bin/ydotool", "click", "0x05"],
    ]


def test_ydotool_press_command_aliases_hotkey():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.press_command(["ctrl", "l"]) == ["/usr/bin/ydotool", "key", "ctrl+l"]


def test_ydotool_move_and_drag_commands():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.move_commands(10, 20) == [["/usr/bin/ydotool", "mousemove", "10", "20"]]
    assert backend.drag_commands(1, 2, 30, 40) == [
        ["/usr/bin/ydotool", "mousemove", "1", "2"],
        ["/usr/bin/ydotool", "click", "0x40"],
        ["/usr/bin/ydotool", "mousemove", "30", "40"],
        ["/usr/bin/ydotool", "click", "0x80"],
    ]


def test_ydotool_swipe_command_uses_scroll_axis():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.swipe_commands(dx=0, dy=-2) == [
        ["/usr/bin/ydotool", "click", "0x05"],
        ["/usr/bin/ydotool", "click", "0x05"],
    ]


def test_xdotool_commands_use_x11_surface():
    backend = XdotoolInputBackend(binary="/usr/bin/xdotool")

    assert backend.click_commands(10, 20) == [
        ["/usr/bin/xdotool", "mousemove", "10", "20"],
        ["/usr/bin/xdotool", "click", "1"],
    ]
    assert backend.type_command("hello") == ["/usr/bin/xdotool", "type", "--clearmodifiers", "hello"]
    assert backend.hotkey_command(["ctrl", "l"]) == ["/usr/bin/xdotool", "key", "ctrl+l"]


@pytest.mark.skipif(shutil.which("ydotool") is None, reason="ydotool not installed")
def test_ydotool_click_smoke():
    if not Path("/dev/uinput").exists():
        pytest.skip("/dev/uinput is unavailable")
    backend = YdotoolInputBackend()
    # Move to a safe corner — won't interact with anything
    # We use a try-except because ydotoold might not be running in all environments
    try:
        backend.click(0, 0)
    except subprocess.CalledProcessError as e:
        if e.returncode:
            pytest.skip(f"ydotool input backend unavailable: return code {e.returncode}")
        raise


def test_input_readiness_reports_missing_binary(monkeypatch):
    monkeypatch.setattr("shutil.which", lambda name: None)

    assert YdotoolInputBackend.auto().ready().ok is False


def test_ydotool_readiness_requires_uinput_or_daemon(monkeypatch):
    monkeypatch.setattr(input_backend, "_ydotoold_running", lambda: False, raising=False)
    monkeypatch.setattr(input_backend, "_uinput_available", lambda: False, raising=False)

    readiness = YdotoolInputBackend(binary="/usr/bin/ydotool").ready()

    assert readiness.ok is False
    assert "ydotoold" in readiness.message


def test_ydotool_readiness_accepts_daemon(monkeypatch):
    monkeypatch.setattr(input_backend, "_ydotoold_running", lambda: True, raising=False)
    monkeypatch.setattr(input_backend, "_uinput_available", lambda: False, raising=False)

    assert YdotoolInputBackend(binary="/usr/bin/ydotool").ready().ok is True


def test_xdotool_readiness_only_requires_binary():
    assert XdotoolInputBackend(binary="/usr/bin/xdotool").ready().ok is True
