import json
import subprocess

import pytest

from peekaboo_linux.backends.gnome_extension import (
    ElementNotFoundError,
    GnomeExtensionClient,
    GnomeExtensionManager,
    UnsupportedCapabilityError,
)


class FakeBus:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def call_sync(self, name, path, interface, method, parameters, reply_type, flags, timeout, cancellable):
        self.calls.append({"name": name, "path": path, "interface": interface, "method": method, "parameters": parameters})
        return self.responses.pop(0)


class FakeVariant:
    def __init__(self, value):
        self.value = value

    def unpack(self):
        return self.value


def test_gnome_extension_client_parses_window_list_json():
    bus = FakeBus([FakeVariant((json.dumps({"ok": True, "windows": [{"id": "w1", "title": "Terminal", "app": "org.gnome.Terminal", "bounds": {"x": 1, "y": 2, "width": 640, "height": 480}}]}),))])
    client = GnomeExtensionClient(bus=bus, variant_factory=lambda signature, value: (signature, value))

    windows = client.list_windows()

    assert [window.to_dict() for window in windows] == [
        {"id": "w1", "title": "Terminal", "app": "org.gnome.Terminal", "bounds": {"x": 1, "y": 2, "width": 640, "height": 480}}
    ]
    assert bus.calls[0]["method"] == "ListWindows"


def test_gnome_extension_client_maps_not_found_error():
    bus = FakeBus([FakeVariant((json.dumps({"ok": False, "error": {"code": "element_not_found", "message": "missing"}}),))])
    client = GnomeExtensionClient(bus=bus, variant_factory=lambda signature, value: (signature, value))

    with pytest.raises(ElementNotFoundError, match="missing"):
        client.focus_window("missing")


def test_gnome_extension_client_maps_unsupported_error():
    bus = FakeBus([FakeVariant((json.dumps({"ok": False, "error": {"code": "unsupported_capability", "message": "disabled"}}),))])
    client = GnomeExtensionClient(bus=bus, variant_factory=lambda signature, value: (signature, value))

    with pytest.raises(UnsupportedCapabilityError, match="disabled"):
        client.move_window("w1", 10, 20)


def test_gnome_extension_manager_installs_source_tree(monkeypatch, tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "metadata.json").write_text("{}", encoding="utf-8")
    target = tmp_path / "extensions" / "peekaboo"
    copies = []
    monkeypatch.setattr("shutil.copytree", lambda src, dst, dirs_exist_ok: copies.append((src, dst, dirs_exist_ok)))

    manager = GnomeExtensionManager(source_dir=source, install_dir=target)

    assert manager.install()["installed"] is True
    assert copies == [(source, target, True)]


def test_gnome_extension_manager_enable_disable_shell_command(monkeypatch, tmp_path):
    calls = []

    def fake_run(command, check, capture_output=False, text=False):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    manager = GnomeExtensionManager(source_dir=tmp_path, install_dir=tmp_path / "installed", uuid="peekaboo@test")

    assert manager.enable()["enabled"] is True
    assert manager.disable()["enabled"] is False
    assert calls == [["gnome-extensions", "enable", "peekaboo@test"], ["gnome-extensions", "disable", "peekaboo@test"]]


def test_gnome_extension_manager_enabled_falls_back_to_gsettings(monkeypatch, tmp_path):
    def fake_run(command, check, capture_output=False, text=False):
        if command == ["gnome-extensions", "list", "--enabled"]:
            raise subprocess.CalledProcessError(2, command, stderr="Failed to connect to GNOME Shell")
        if command == ["gsettings", "get", "org.gnome.shell", "enabled-extensions"]:
            return subprocess.CompletedProcess(command, 0, stdout="['peekaboo@test']\n")
        raise AssertionError(command)

    monkeypatch.setattr(subprocess, "run", fake_run)
    manager = GnomeExtensionManager(source_dir=tmp_path, install_dir=tmp_path / "installed", uuid="peekaboo@test")

    assert manager._enabled() is True
