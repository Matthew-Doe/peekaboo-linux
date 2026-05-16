import shutil
import subprocess
from pathlib import Path

import pytest

import peekaboo_linux.backends.input as input_backend
from peekaboo_linux.backends.input import (
    GnomeRemoteDesktopBackend,
    HybridInputBackend,
    PortalInputUnavailable,
    PortalSession,
    PortalTokenStore,
    RemoteDesktopPortalClient,
    XdotoolInputBackend,
    YdotoolInputBackend,
)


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


class FakePortalRunner:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.calls = []

    def request(self, interface, method, signature, args):
        self.requests.append({"interface": interface, "method": method, "signature": signature, "args": args})
        return self.responses.pop(0)

    def call(self, interface, method, signature, args):
        self.calls.append({"interface": interface, "method": method, "signature": signature, "args": args})


def test_portal_setup_requests_devices_sources_and_returns_restore_token(tmp_path):
    runner = FakePortalRunner(
        [
            {"session_handle": "/org/freedesktop/portal/session/one"},
            {},
            {},
            {"restore_token": "restore-2", "streams": [(7, {"position": (0, 0), "size": (1920, 1080)})]},
        ]
    )
    client = RemoteDesktopPortalClient(runner)

    session = client.setup_session()

    assert session == PortalSession(handle="/org/freedesktop/portal/session/one", stream_id=7, restore_token="restore-2")
    assert [(call["interface"], call["method"], call["signature"]) for call in runner.requests] == [
        ("org.freedesktop.portal.RemoteDesktop", "CreateSession", "(a{sv})"),
        ("org.freedesktop.portal.RemoteDesktop", "SelectDevices", "(oa{sv})"),
        ("org.freedesktop.portal.ScreenCast", "SelectSources", "(oa{sv})"),
        ("org.freedesktop.portal.RemoteDesktop", "Start", "(osa{sv})"),
    ]
    assert runner.requests[0]["args"][0]["session_handle_token"].startswith("peekaboo_session_")
    assert runner.requests[1]["args"][1] == {"types": 3, "persist_mode": 2}
    assert runner.requests[2]["args"][1] == {"types": 1, "multiple": False}


def test_gnome_portal_setup_stores_restore_token(tmp_path):
    store = PortalTokenStore(tmp_path / "gnome-input.json")

    class Portal:
        def setup_session(self):
            return PortalSession(handle="/session", stream_id=11, restore_token="token-1")

    backend = GnomeRemoteDesktopBackend(portal=Portal(), token_store=store)

    result = backend.setup()

    assert result == {"backend": "gnome-remote-desktop", "restore_token": "configured", "stream_id": 11}
    assert store.load() == "token-1"


def test_gnome_portal_absolute_click_sends_expected_remote_desktop_calls(tmp_path):
    store = PortalTokenStore(tmp_path / "gnome-input.json")
    store.save("token-1")
    runner = FakePortalRunner(
        [
            {"session_handle": "/org/freedesktop/portal/session/two"},
            {},
            {},
            {"restore_token": "token-2", "streams": [(44, {"position": (0, 0), "size": (1920, 1080)})]},
        ]
    )
    backend = GnomeRemoteDesktopBackend(portal=RemoteDesktopPortalClient(runner), token_store=store)

    backend.click(10, 20)

    assert store.load() == "token-2"
    assert [(call["method"], call["signature"], call["args"]) for call in runner.calls] == [
        ("NotifyPointerMotionAbsolute", "(oa{sv}udd)", ("/org/freedesktop/portal/session/two", {}, 44, 10.0, 20.0)),
        ("NotifyPointerButton", "(oa{sv}iu)", ("/org/freedesktop/portal/session/two", {}, 272, 1)),
        ("NotifyPointerButton", "(oa{sv}iu)", ("/org/freedesktop/portal/session/two", {}, 272, 0)),
    ]


def test_gnome_portal_keyboard_input_does_not_require_stream(tmp_path):
    store = PortalTokenStore(tmp_path / "gnome-input.json")
    store.save("token-1")
    runner = FakePortalRunner(
        [
            {"session_handle": "/org/freedesktop/portal/session/keyboard"},
            {},
            {"restore_token": "token-2"},
        ]
    )
    backend = GnomeRemoteDesktopBackend(portal=RemoteDesktopPortalClient(runner), token_store=store)

    backend.hotkey(["ctrl", "l"])

    assert [request["method"] for request in runner.requests] == ["CreateSession", "SelectDevices", "Start"]
    assert [(call["method"], call["args"][2], call["args"][3]) for call in runner.calls] == [
        ("NotifyKeyboardKeysym", 65507, 1),
        ("NotifyKeyboardKeysym", 108, 1),
        ("NotifyKeyboardKeysym", 108, 0),
        ("NotifyKeyboardKeysym", 65507, 0),
    ]


def test_gnome_portal_missing_restore_token_is_not_ready(monkeypatch, tmp_path):
    monkeypatch.setattr("peekaboo_linux.platform.detect_desktop", lambda: "gnome")
    monkeypatch.setattr("peekaboo_linux.platform.detect_session_type", lambda: "wayland")
    backend = GnomeRemoteDesktopBackend(portal=object(), token_store=PortalTokenStore(tmp_path / "missing.json"))

    readiness = backend.ready()

    assert readiness.ok is False
    assert "setup" in readiness.message


def test_hybrid_gnome_input_falls_back_to_ydotool_when_portal_unavailable(monkeypatch, tmp_path):
    monkeypatch.setattr("peekaboo_linux.platform.detect_desktop", lambda: "gnome")
    monkeypatch.setattr("peekaboo_linux.platform.detect_session_type", lambda: "wayland")
    store = PortalTokenStore(tmp_path / "missing.json")
    portal = GnomeRemoteDesktopBackend(portal=object(), token_store=store)
    calls = []

    class Fallback:
        def ready(self):
            return input_backend.Readiness(True, "ready")

        def move(self, x, y):
            calls.append(["/usr/bin/ydotool", "mousemove", str(x), str(y)])

    ydotool = Fallback()

    backend = HybridInputBackend(primary=portal, fallback=ydotool)

    backend.move(30, 40)

    assert calls == [["/usr/bin/ydotool", "mousemove", "30", "40"]]


def test_hybrid_gnome_input_reports_unsupported_when_neither_backend_ready(tmp_path):
    portal = GnomeRemoteDesktopBackend(portal=object(), token_store=PortalTokenStore(tmp_path / "missing.json"))
    fallback = YdotoolInputBackend(binary=None)
    backend = HybridInputBackend(primary=portal, fallback=fallback)

    with pytest.raises(PortalInputUnavailable):
        backend.move(30, 40)
