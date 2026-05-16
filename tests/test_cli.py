import json
import subprocess

import pytest

import peekaboo_linux.backends.input as input_backend
from peekaboo_linux.models import AppInfo, Bounds, CaptureResult, Snapshot, UIElement, WindowInfo
from peekaboo_linux import cli
from peekaboo_linux.snapshot import SnapshotStore


def read_json(capsys):
    return json.loads(capsys.readouterr().out)


class FakeCaptureManager:
    @classmethod
    def auto(cls):
        return cls()

    def capture(self, path, area=None, mode="screen", window_id=None):
        return CaptureResult(path=path, backend="fake", mode=mode)


@pytest.fixture(autouse=True)
def configured_ydotool(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setattr(input_backend, "_ydotoold_running", lambda: True, raising=False)
    monkeypatch.setattr(input_backend, "_uinput_available", lambda: True, raising=False)


def test_permissions_status_json_outputs_envelope(capsys):
    exit_code = cli.main(["permissions", "status", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["success"] is True
    assert "checks" in payload["data"]


def test_permissions_setup_gnome_input_invokes_setup(monkeypatch, capsys):
    monkeypatch.setattr(cli, "setup_gnome_input_permissions", lambda: {"backend": "gnome-remote-desktop", "restore_token": "configured", "stream_id": 3})

    exit_code = cli.main(["permissions", "setup", "gnome-input", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["data"] == {"backend": "gnome-remote-desktop", "restore_token": "configured", "stream_id": 3}


def test_permissions_status_accepts_backend_override(capsys):
    exit_code = cli.main(["--backend", "x11", "permissions", "status", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["data"]["override"] == "x11"


def test_permissions_status_accepts_precise_portal_backend(capsys):
    exit_code = cli.main(["--backend", "xdg-desktop-portal", "permissions", "status", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["data"]["override"] == "xdg-desktop-portal"


def test_type_invokes_input_backend(monkeypatch, capsys):
    calls = []

    def fake_run(command, check, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["type", "hello", "--json"])

    assert exit_code == 0
    assert calls == [["/usr/bin/ydotool", "type", "hello"]]
    assert read_json(capsys)["success"] is True


def test_click_invokes_absolute_coordinates(monkeypatch, capsys):
    calls = []

    def fake_run(command, check, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["click", "--x", "552", "--y", "1410", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert calls == [
        ["/usr/bin/ydotool", "mousemove", "552", "1410"],
        ["/usr/bin/ydotool", "click", "1"],
    ]
    assert payload["data"] == {"clicked": {"x": 552, "y": 1410}}


def test_click_on_uses_latest_snapshot(monkeypatch, tmp_path, capsys):
    calls = []
    snapshot = Snapshot(
        id="snapshot-1",
        created_at=100.0,
        elements=[UIElement(id="button-1", role="push button", label="Settings", bounds=Bounds(10, 20, 30, 40))],
    )
    store = SnapshotStore(tmp_path)
    store.save(snapshot)

    def fake_run(command, check, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(cli, "SnapshotStore", lambda: store)
    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["click", "--on", "Settings", "--json"])

    assert exit_code == 0
    assert calls == [
        ["/usr/bin/ydotool", "mousemove", "25", "40"],
        ["/usr/bin/ydotool", "click", "1"],
    ]
    assert read_json(capsys)["data"] == {"clicked": "Settings"}


def test_type_on_resolves_latest_snapshot_element(monkeypatch, tmp_path, capsys):
    calls = []
    snapshot = Snapshot(
        id="snapshot-1",
        created_at=100.0,
        elements=[UIElement(id="field-1", role="text", label="Name", bounds=Bounds(10, 20, 30, 40))],
    )
    store = SnapshotStore(tmp_path)
    store.save(snapshot)

    def fake_run(command, check, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(cli, "SnapshotStore", lambda: store)
    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["type", "Matthew", "--on", "Name", "--json"])

    assert exit_code == 0
    assert calls == [
        ["/usr/bin/ydotool", "mousemove", "25", "40"],
        ["/usr/bin/ydotool", "click", "1"],
        ["/usr/bin/ydotool", "type", "Matthew"],
    ]
    assert read_json(capsys)["data"] == {"typed": "Matthew", "on": "Name"}


def test_perform_action_returns_supported_action(monkeypatch, tmp_path, capsys):
    snapshot = Snapshot(
        id="snapshot-1",
        created_at=100.0,
        elements=[UIElement(id="button-1", role="button", label="Save", bounds=Bounds(0, 0, 10, 10), actions=["click"])],
    )
    store = SnapshotStore(tmp_path)
    store.save(snapshot)
    monkeypatch.setattr(cli, "SnapshotStore", lambda: store)

    exit_code = cli.main(["perform-action", "--on", "Save", "--action", "click", "--json"])

    assert exit_code == 0
    assert read_json(capsys)["data"] == {"performed": "click", "on": "Save"}


def test_clean_prunes_snapshots(monkeypatch, tmp_path, capsys):
    store = SnapshotStore(tmp_path)
    store.save(Snapshot(id="old", created_at=1.0, elements=[]))
    monkeypatch.setattr(cli, "SnapshotStore", lambda: store)

    exit_code = cli.main(["clean", "--older-than", "5", "--json"])

    assert exit_code == 0
    assert read_json(capsys)["data"] == {"removed": ["old"]}


def test_image_json_outputs_capture_envelope(monkeypatch, capsys):
    monkeypatch.setattr(cli, "CaptureManager", FakeCaptureManager)

    exit_code = cli.main(["image", "--mode", "screen", "--path", "/tmp/screen.png", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload == {
        "success": True,
        "data": {"path": "/tmp/screen.png", "backend": "fake", "mode": "screen"},
        "error": None,
    }


def test_image_area_passes_bounds_to_capture_manager(monkeypatch, capsys):
    calls = []

    class AreaCaptureManager:
        @classmethod
        def auto(cls):
            return cls()

        def capture(self, path, area=None, mode="screen", window_id=None):
            calls.append({"path": path, "area": area, "mode": mode, "window_id": window_id})
            return CaptureResult(path=path, backend="fake", mode=mode)

    monkeypatch.setattr(cli, "CaptureManager", AreaCaptureManager)

    exit_code = cli.main(["image", "--mode", "area", "--area", "1,2,30,40", "--path", "/tmp/area.png", "--json"])

    assert exit_code == 0
    assert calls[0]["area"].to_dict() == {"x": 1, "y": 2, "width": 30, "height": 40}
    assert read_json(capsys)["data"]["mode"] == "area"


def test_unimplemented_portal_capture_returns_unsupported(monkeypatch, capsys):
    class UnsupportedCaptureManager:
        @classmethod
        def auto(cls):
            return cls()

        def capture(self, path, area=None, mode="screen", window_id=None):
            raise cli.CaptureError("xdg-desktop-portal capture is not implemented in this MVP")

    monkeypatch.setattr(cli, "CaptureManager", UnsupportedCaptureManager)
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")

    exit_code = cli.main(["image", "--mode", "screen", "--path", "/tmp/screen.png", "--json"])

    payload = read_json(capsys)
    assert exit_code == 2
    assert payload["error"]["code"] == "unsupported_capability"
    assert payload["error"]["details"]["feature"] == "screenshot"


def test_unavailable_portal_screenshot_interface_returns_unsupported(monkeypatch, capsys):
    class UnavailablePortalCaptureManager:
        @classmethod
        def auto(cls):
            return cls()

        def capture(self, path, area=None, mode="screen", window_id=None):
            raise cli.CaptureError("xdg-desktop-portal: No such interface org.freedesktop.portal.Screenshot")

    monkeypatch.setattr(cli, "CaptureManager", UnavailablePortalCaptureManager)
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")

    exit_code = cli.main(["image", "--mode", "screen", "--path", "/tmp/screen.png", "--json"])

    payload = read_json(capsys)
    assert exit_code == 2
    assert payload["error"]["code"] == "unsupported_capability"
    assert payload["error"]["details"]["feature"] == "screenshot"


def test_list_screens_outputs_envelope(monkeypatch, capsys):
    class FakeScreenManager:
        @classmethod
        def auto(cls):
            return cls()

        def list_screens(self):
            return [cli.ScreenInfo(id="screen-1", name="Built-in", bounds=Bounds(0, 0, 100, 200))]

    monkeypatch.setattr(cli, "ScreenManager", FakeScreenManager)

    exit_code = cli.main(["list", "screens", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["data"] == {
        "screens": [{"id": "screen-1", "name": "Built-in", "bounds": {"x": 0, "y": 0, "width": 100, "height": 200}, "scale": 1.0}]
    }


def test_see_json_outputs_snapshot_envelope(monkeypatch, tmp_path, capsys):
    snapshot = Snapshot(
        id="snapshot-1",
        created_at=100.0,
        elements=[UIElement(id="app-1", role="application", label="Calculator", bounds=Bounds(0, 0, 10, 10))],
    )

    monkeypatch.setattr(cli, "snapshot_accessibility_tree", lambda: snapshot)
    monkeypatch.setattr(cli, "SnapshotStore", lambda: SnapshotStore(tmp_path))

    exit_code = cli.main(["see", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["success"] is True
    assert payload["data"]["id"] == "snapshot-1"
    assert payload["data"]["elements"][0]["label"] == "Calculator"


def test_click_requires_target_or_coordinates(capsys):
    exit_code = cli.main(["click", "--json"])

    payload = read_json(capsys)
    assert exit_code == 2
    assert payload["success"] is False
    assert payload["error"]["code"] == "invalid_arguments"


def test_hotkey_invokes_input_backend(monkeypatch, capsys):
    calls = []

    def fake_run(command, check, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["hotkey", "ctrl", "l", "--json"])

    assert exit_code == 0
    assert calls == [["/usr/bin/ydotool", "key", "ctrl+l"]]
    assert read_json(capsys)["data"] == {"keys": ["ctrl", "l"]}


def test_press_alias_invokes_input_backend(monkeypatch, capsys):
    calls = []

    def fake_run(command, check, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["press", "enter", "--json"])

    assert exit_code == 0
    assert calls == [["/usr/bin/ydotool", "key", "enter"]]
    assert read_json(capsys)["data"] == {"keys": ["enter"]}


def test_move_invokes_input_backend(monkeypatch, capsys):
    calls = []

    def fake_run(command, check, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["move", "--x", "10", "--y", "20", "--json"])

    assert exit_code == 0
    assert calls == [["/usr/bin/ydotool", "mousemove", "10", "20"]]
    assert read_json(capsys)["data"] == {"moved": {"x": 10, "y": 20}}


def test_input_command_missing_backend_returns_unsupported(monkeypatch, capsys):
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr("shutil.which", lambda name: None)

    exit_code = cli.main(["move", "--x", "10", "--y", "20", "--json"])

    payload = read_json(capsys)
    assert exit_code == 2
    assert payload["error"]["code"] == "unsupported_capability"
    assert payload["error"]["details"]["feature"] == "input"


def test_input_backend_runtime_failure_returns_unsupported(monkeypatch, capsys):
    class FailingInputBackend:
        def ready(self):
            return type("Readiness", (), {"ok": True})()

        def move(self, x, y):
            raise RuntimeError("No screen cast active")

    from peekaboo_linux.backends.input import InputManager

    monkeypatch.setattr(InputManager, "auto", lambda: FailingInputBackend())
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")

    exit_code = cli.main(["move", "--x", "10", "--y", "20", "--json"])

    payload = read_json(capsys)
    assert exit_code == 2
    assert payload["error"]["code"] == "unsupported_capability"
    assert payload["error"]["details"]["feature"] == "input"


def test_drag_invokes_input_backend(monkeypatch, capsys):
    calls = []

    def fake_run(command, check, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["drag", "--from", "1,2", "--to", "30,40", "--json"])

    assert exit_code == 0
    assert calls[0] == ["/usr/bin/ydotool", "mousemove", "1", "2"]
    assert calls[1] == ["/usr/bin/ydotool", "click", "0x40"]
    assert calls[-1] == ["/usr/bin/ydotool", "click", "0x80"]
    assert read_json(capsys)["data"] == {"from": {"x": 1, "y": 2}, "to": {"x": 30, "y": 40}}


def test_scroll_invokes_input_backend(monkeypatch, capsys):
    calls = []

    def fake_run(command, check, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["scroll", "--dy", "-2", "--json"])

    assert exit_code == 0
    assert calls == [
        ["/usr/bin/ydotool", "click", "0x05"],
        ["/usr/bin/ydotool", "click", "0x05"],
    ]
    assert read_json(capsys)["data"] == {"dx": 0, "dy": -2}


def test_list_apps_outputs_envelope(monkeypatch, capsys):
    monkeypatch.setattr(cli, "list_apps", lambda: [AppInfo(id="org.example.App", name="Example", pid=42)])

    exit_code = cli.main(["list", "apps", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["data"] == {"apps": [{"id": "org.example.App", "name": "Example", "pid": 42}]}


def test_list_windows_outputs_envelope(monkeypatch, capsys):
    monkeypatch.setattr(cli, "list_windows", lambda: [WindowInfo(id="0x1", title="Example", app="Example")])

    exit_code = cli.main(["list", "windows", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["data"] == {"windows": [{"id": "0x1", "title": "Example", "app": "Example", "bounds": None}]}


def test_app_launch_invokes_backend(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "launch_app", lambda app_id: calls.append(app_id))

    exit_code = cli.main(["app", "launch", "org.example.App", "--json"])

    assert exit_code == 0
    assert calls == ["org.example.App"]
    assert read_json(capsys)["data"] == {"launched": "org.example.App"}


def test_window_focus_invokes_backend(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "focus_window", lambda window_id: calls.append(window_id))
    monkeypatch.setattr(cli, "detect_session_type", lambda: "x11")

    exit_code = cli.main(["window", "focus", "0x1", "--json"])

    assert exit_code == 0
    assert calls == ["0x1"]
    assert read_json(capsys)["data"] == {"focused": "0x1"}


def test_window_focus_wayland_uses_atspi(monkeypatch, capsys):
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")
    
    from peekaboo_linux.backends import windows
    called = False
    def mock_focus(id):
        nonlocal called
        called = True
        return True
    monkeypatch.setattr(windows, "focus_atspi_element", mock_focus)

    exit_code = cli.main(["window", "focus", "0x1", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["data"]["focused"] == "0x1"
    assert called


def test_window_close_wayland_missing_element_returns_not_found(monkeypatch, capsys):
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr(cli, "close_window", lambda window_id: (_ for _ in ()).throw(RuntimeError(f"Could not close AT-SPI window {window_id}")))

    exit_code = cli.main(["window", "close", "missing-window", "--json"])

    payload = read_json(capsys)
    assert exit_code == 2
    assert payload["error"]["code"] == "element_not_found"


def test_window_move_wayland_returns_unsupported(monkeypatch, capsys):
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr(cli, "move_window", lambda window_id, x, y: (_ for _ in ()).throw(cli.UnsupportedCapabilityError("extension missing")))

    exit_code = cli.main(["window", "move", "0x1", "--x", "10", "--y", "20", "--json"])

    payload = read_json(capsys)
    assert exit_code == 2
    assert payload["error"]["code"] == "unsupported_capability"
    assert payload["error"]["details"]["feature"] == "window_control"


def test_window_move_wayland_uses_gnome_extension_when_available(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr(cli, "move_window", lambda window_id, x, y: calls.append((window_id, x, y)))

    exit_code = cli.main(["window", "move", "window-1", "--x", "10", "--y", "20", "--json"])

    assert exit_code == 0
    assert calls == [("window-1", 10, 20)]
    assert read_json(capsys)["data"] == {"moved": "window-1", "x": 10, "y": 20}


def test_app_switch_wayland_returns_unsupported(monkeypatch, capsys):
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")

    exit_code = cli.main(["app", "switch", "org.example.App", "--json"])

    payload = read_json(capsys)
    assert exit_code == 2
    assert payload["error"]["code"] == "unsupported_capability"
    assert payload["error"]["details"]["feature"] == "app_control"


def test_space_list_outputs_workspaces(monkeypatch, capsys):
    monkeypatch.setattr(cli, "detect_session_type", lambda: "x11")
    monkeypatch.setattr(cli, "list_workspaces", lambda: [{"id": "0", "name": "Desktop 1", "current": True}])

    exit_code = cli.main(["space", "list", "--json"])

    assert exit_code == 0
    assert read_json(capsys)["data"] == {"spaces": [{"id": "0", "name": "Desktop 1", "current": True}]}


def test_space_list_wayland_uses_backend(monkeypatch, capsys):
    monkeypatch.setattr(cli, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(cli, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr(cli, "list_workspaces", lambda: [{"id": "0", "name": "Workspace 1", "current": True}])

    exit_code = cli.main(["space", "list", "--json"])

    assert exit_code == 0
    assert read_json(capsys)["data"] == {"spaces": [{"id": "0", "name": "Workspace 1", "current": True}]}


def test_menu_list_uses_snapshot(monkeypatch, tmp_path, capsys):
    store = SnapshotStore(tmp_path)
    store.save(Snapshot(id="snapshot-1", created_at=1.0, elements=[UIElement(id="menu-1", role="menu", label="File", bounds=Bounds(0, 0, 1, 1))]))
    monkeypatch.setattr(cli, "SnapshotStore", lambda: store)

    exit_code = cli.main(["menu", "list", "--json"])

    assert exit_code == 0
    assert read_json(capsys)["data"]["menus"][0]["label"] == "File"


def test_config_show_outputs_config(monkeypatch, tmp_path, capsys):
    config_path = tmp_path / "config.json"
    config_path.write_text('{"providers":{"ollama":{"base_url":"http://localhost:11434"}}}', encoding="utf-8")
    monkeypatch.setattr(cli, "default_config_path", lambda: config_path)

    exit_code = cli.main(["config", "show", "--json"])

    assert exit_code == 0
    assert read_json(capsys)["data"]["providers"]["ollama"]["base_url"] == "http://localhost:11434"


def test_tools_lists_cli_surface(capsys):
    exit_code = cli.main(["tools", "--json"])

    assert exit_code == 0
    assert "click" in read_json(capsys)["data"]["tools"]


def test_completions_outputs_shell(capsys):
    exit_code = cli.main(["completions", "bash", "--json"])

    assert exit_code == 0
    assert read_json(capsys)["data"] == {"shell": "bash"}


def test_run_executes_script_commands(monkeypatch, tmp_path, capsys):
    script = tmp_path / "script.json"
    script.write_text(json.dumps([["permissions", "status", "--json"]]), encoding="utf-8")

    exit_code = cli.main(["run", str(script), "--json"])

    assert exit_code == 0
    assert read_json(capsys)["data"]["commands"] == 1


def test_agent_reports_capabilities(capsys):
    exit_code = cli.main(["agent", "--goal", "inspect desktop", "--json"])

    assert exit_code == 0
    payload = read_json(capsys)
    assert payload["data"]["goal"] == "inspect desktop"
    assert "capabilities" in payload["data"]["permissions"]


def test_gnome_extension_status_uses_manager(monkeypatch, capsys):
    monkeypatch.setattr(
        cli,
        "gnome_extension_status",
        lambda: {"available": True, "installed": True, "enabled": True, "dbus_ready": True, "required": True},
    )

    exit_code = cli.main(["gnome-extension", "status", "--json"])

    assert exit_code == 0
    assert read_json(capsys)["data"] == {"available": True, "installed": True, "enabled": True, "dbus_ready": True, "required": True}


def test_gnome_extension_install_enable_disable_use_manager(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "install_gnome_extension", lambda: calls.append("install") or {"installed": True})
    monkeypatch.setattr(cli, "enable_gnome_extension", lambda: calls.append("enable") or {"enabled": True})
    monkeypatch.setattr(cli, "disable_gnome_extension", lambda: calls.append("disable") or {"enabled": False})

    assert cli.main(["gnome-extension", "install", "--json"]) == 0
    assert read_json(capsys)["data"] == {"installed": True}
    assert cli.main(["gnome-extension", "enable", "--json"]) == 0
    assert read_json(capsys)["data"] == {"enabled": True}
    assert cli.main(["gnome-extension", "disable", "--json"]) == 0
    assert read_json(capsys)["data"] == {"enabled": False}
    assert calls == ["install", "enable", "disable"]
