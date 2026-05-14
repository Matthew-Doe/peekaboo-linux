import os
import socket
import sys
import types

import pytest

from peekaboo_linux.backends.accessibility import (
    assert_atspi_bus_connectable,
    discover_atspi_bus_address,
    ensure_atspi_bus_address,
    get_accessibility_desktop,
    suppress_native_stderr,
)


def test_accessibility_desktop_uses_gi_atspi_when_pyatspi_missing(monkeypatch):
    class FakeAtspi:
        @staticmethod
        def get_desktop(index):
            return f"desktop-{index}"

    original_import = __import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "pyatspi":
            raise ImportError("missing pyatspi")
        return original_import(name, globals, locals, fromlist, level)

    gi = types.ModuleType("gi")
    gi.require_version = lambda namespace, version: None
    repository = types.ModuleType("gi.repository")
    repository.Atspi = FakeAtspi
    monkeypatch.setattr("builtins.__import__", fake_import)
    monkeypatch.setattr("peekaboo_linux.backends.accessibility.assert_atspi_bus_connectable", lambda address: None)
    monkeypatch.setitem(sys.modules, "gi", gi)
    monkeypatch.setitem(sys.modules, "gi.repository", repository)

    assert get_accessibility_desktop() == "desktop-0"


def test_accessibility_desktop_errors_when_no_binding(monkeypatch):
    original_import = __import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name in {"pyatspi", "gi"}:
            raise ImportError(f"missing {name}")
        return original_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr("builtins.__import__", fake_import)
    monkeypatch.setattr("peekaboo_linux.backends.accessibility.assert_atspi_bus_connectable", lambda address: None)

    with pytest.raises(RuntimeError, match="No AT-SPI Python binding"):
        get_accessibility_desktop()


def test_discover_atspi_bus_address_finds_runtime_socket(tmp_path):
    socket_path = tmp_path / "at-spi" / "bus_1"
    socket_path.parent.mkdir()
    socket_path.touch()

    assert discover_atspi_bus_address(tmp_path) == f"unix:path={socket_path}"


def test_ensure_atspi_bus_address_sets_missing_env(monkeypatch, tmp_path):
    socket_path = tmp_path / "at-spi" / "bus_1"
    socket_path.parent.mkdir()
    socket_path.touch()
    monkeypatch.delenv("AT_SPI_BUS_ADDRESS", raising=False)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))

    assert ensure_atspi_bus_address() == f"unix:path={socket_path}"
    assert os.environ["AT_SPI_BUS_ADDRESS"] == f"unix:path={socket_path}"


def test_assert_atspi_bus_connectable_reports_blocked_socket(monkeypatch):
    class FakeSocket:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return None

        def connect(self, path):
            raise PermissionError("blocked")

    monkeypatch.setattr(socket, "socket", lambda family, kind: FakeSocket())

    with pytest.raises(RuntimeError, match="Cannot connect to AT-SPI bus"):
        assert_atspi_bus_connectable("unix:path=/run/user/1000/at-spi/bus_1")


def test_suppress_native_stderr_hides_fd_level_noise(capfd):
    with suppress_native_stderr():
        os.write(2, b"native warning\n")

    captured = capfd.readouterr()
    assert captured.err == ""
