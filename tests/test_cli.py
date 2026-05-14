import json
import subprocess

from peekaboo_linux import cli


def test_permissions_status_json_outputs_envelope(capsys):
    exit_code = cli.main(["permissions", "status", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["success"] is True
    assert "checks" in payload["data"]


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
    assert json.loads(capsys.readouterr().out)["success"] is True


def test_click_invokes_absolute_coordinates(monkeypatch, capsys):
    calls = []

    def fake_run(command, check):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/ydotool")

    exit_code = cli.main(["click", "--x", "552", "--y", "1410", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert calls == [
        ["/usr/bin/ydotool", "mousemove", "--absolute", "552", "1410"],
        ["/usr/bin/ydotool", "click", "1"],
    ]
    assert payload["data"] == {"clicked": {"x": 552, "y": 1410}}
