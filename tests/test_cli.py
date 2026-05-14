import json
import subprocess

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


def test_permissions_status_json_outputs_envelope(capsys):
    exit_code = cli.main(["permissions", "status", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["success"] is True
    assert "checks" in payload["data"]


def test_permissions_status_accepts_backend_override(capsys):
    exit_code = cli.main(["--backend", "x11", "permissions", "status", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert payload["data"]["override"] == "x11"


def test_type_invokes_input_backend(monkeypatch, capsys):
    calls = []

    def fake_run(command, check):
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

    def fake_run(command, check):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["click", "--x", "552", "--y", "1410", "--json"])

    payload = read_json(capsys)
    assert exit_code == 0
    assert calls == [
        ["/usr/bin/ydotool", "mousemove", "--absolute", "552", "1410"],
        ["/usr/bin/ydotool", "click", "1"],
    ]
    assert payload["data"] == {"clicked": {"x": 552, "y": 1410}}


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

    def fake_run(command, check):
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

    def fake_run(command, check):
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

    def fake_run(command, check):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["move", "--x", "10", "--y", "20", "--json"])

    assert exit_code == 0
    assert calls == [["/usr/bin/ydotool", "mousemove", "--absolute", "10", "20"]]
    assert read_json(capsys)["data"] == {"moved": {"x": 10, "y": 20}}


def test_drag_invokes_input_backend(monkeypatch, capsys):
    calls = []

    def fake_run(command, check):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["drag", "--from", "1,2", "--to", "30,40", "--json"])

    assert exit_code == 0
    assert calls[0] == ["/usr/bin/ydotool", "mousemove", "--absolute", "1", "2"]
    assert calls[-1] == ["/usr/bin/ydotool", "mouseup", "0x01"]
    assert read_json(capsys)["data"] == {"from": {"x": 1, "y": 2}, "to": {"x": 30, "y": 40}}


def test_scroll_invokes_input_backend(monkeypatch, capsys):
    calls = []

    def fake_run(command, check):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["scroll", "--dy", "-2", "--json"])

    assert exit_code == 0
    assert calls == [["/usr/bin/ydotool", "click", "0x05", "click", "0x05"]]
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
