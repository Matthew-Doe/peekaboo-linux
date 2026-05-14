import subprocess

import pytest

from peekaboo_linux.backends.input import YdotoolInputBackend


def test_ydotool_click_command():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.click_commands(10, 20) == [
        ["/usr/bin/ydotool", "mousemove", "10", "20"],
        ["/usr/bin/ydotool", "click", "1"],
    ]


def test_ydotool_click_runs_move_then_click(monkeypatch):
    calls = []
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    def fake_run(command, check):
        calls.append(command)

    monkeypatch.setattr("subprocess.run", fake_run)

    backend.click(10, 20)

    assert calls == [
        ["/usr/bin/ydotool", "mousemove", "10", "20"],
        ["/usr/bin/ydotool", "click", "1"],
    ]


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


def test_ydotool_scroll_command():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.scroll_command(dx=0, dy=-3) == ["/usr/bin/ydotool", "click", "0x05", "click", "0x05", "click", "0x05"]


def test_input_readiness_reports_missing_binary(monkeypatch):
    monkeypatch.setattr("shutil.which", lambda name: None)

    assert YdotoolInputBackend.auto().ready().ok is False
