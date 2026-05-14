import subprocess

import pytest

from peekaboo_linux.backends.input import YdotoolInputBackend


def test_ydotool_click_command():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.click_command(10, 20) == ["/usr/bin/ydotool", "mousemove", "--absolute", "10", "20", "click", "0xC0"]


def test_ydotool_type_command():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.type_command("hello") == ["/usr/bin/ydotool", "type", "hello"]


def test_ydotool_hotkey_command_uses_legacy_key_surface():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.hotkey_command(["ctrl", "alt", "t"]) == ["/usr/bin/ydotool", "key", "29:1", "56:1", "20:1", "20:0", "56:0", "29:0"]


def test_ydotool_hotkey_supports_browser_address_shortcut():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.hotkey_command(["ctrl", "l"]) == ["/usr/bin/ydotool", "key", "29:1", "38:1", "38:0", "29:0"]


def test_ydotool_scroll_command():
    backend = YdotoolInputBackend(binary="/usr/bin/ydotool")

    assert backend.scroll_command(dx=0, dy=-3) == ["/usr/bin/ydotool", "click", "0x05", "click", "0x05", "click", "0x05"]


def test_input_readiness_reports_missing_binary(monkeypatch):
    monkeypatch.setattr("shutil.which", lambda name: None)

    assert YdotoolInputBackend.auto().ready().ok is False
