import shutil

import peekaboo_linux.backends.registry as registry
from peekaboo_linux.backends.registry import BackendSelection, capability_error, select_backends


def test_select_backends_reports_gnome_wayland_public_api_stack(monkeypatch):
    monkeypatch.setattr(
        registry,
        "_available",
        lambda name: name in {"gdk", "gi.repository.Gio", "ydotool"},
    )

    selection = select_backends(desktop="gnome", session_type="wayland")

    assert selection.session_type == "wayland"
    assert selection.desktop == "gnome"
    assert selection.backends["capture"].fallback_order == ["xdg-desktop-portal"]
    assert selection.backends["capture"].selected == "xdg-desktop-portal"
    assert selection.capabilities["screenshot"]["backend"] == "xdg-desktop-portal"
    assert selection.backends["input"].fallback_order == ["gnome-remote-desktop", "ydotool"]
    assert selection.backends["input"].selected == "gnome-remote-desktop"
    assert selection.capabilities["input"]["backend"] == "gnome-remote-desktop"
    assert selection.backends["screen"].selected == "gdk"
    assert selection.backends["window"].selected is None
    assert selection.backends["window"].fallback_order == ["gnome-shell-extension", "at-spi"]
    assert selection.capabilities["window_control"]["ok"] is False
    assert selection.capabilities["window_control"]["error_code"] == "unsupported_capability"


def test_select_backends_reports_gnome_extension_window_and_workspace_control(monkeypatch):
    monkeypatch.setattr(
        registry,
        "_available",
        lambda name: name in {"gdk", "gi.repository.Gio", "gnome-shell-extension"},
    )

    selection = select_backends(desktop="gnome", session_type="wayland")

    assert selection.backends["window"].selected == "gnome-shell-extension"
    assert selection.capabilities["window_list"] == {"ok": True, "backend": "gnome-shell-extension"}
    assert selection.capabilities["window_control"] == {"ok": True, "backend": "gnome-shell-extension"}
    assert selection.capabilities["workspaces"] == {"ok": True, "backend": "gnome-shell-extension"}


def test_portal_override_reports_precise_backend_name(monkeypatch):
    monkeypatch.setattr(registry, "_available", lambda name: False)

    selection = select_backends(desktop="gnome", session_type="wayland", override="portal")

    assert selection.override == "xdg-desktop-portal"
    assert selection.backends["capture"].selected == "xdg-desktop-portal"
    assert selection.backends["capture"].missing_dependencies == ["gi.repository.Gio"]


def test_select_backends_reports_x11_stack_when_dependencies_exist(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")

    selection = select_backends(desktop="generic", session_type="x11")

    assert selection.backends["capture"].selected == "x11"
    assert selection.backends["input"].selected == "xdotool"
    assert selection.backends["screen"].selected == "xrandr"
    assert selection.backends["window"].selected == "ewmh"
    assert selection.capabilities["input"]["ok"] is True
    assert selection.capabilities["window_control"]["ok"] is True


def test_backend_override_forces_selected_backend(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)

    selection = select_backends(desktop="generic", session_type="wayland", override="grim")

    assert selection.override == "grim"
    assert selection.backends["capture"].selected == "grim"
    assert selection.backends["capture"].missing_dependencies == ["grim"]


def test_backend_selection_serializes_stable_contract():
    selection = BackendSelection(
        session_type="wayland",
        desktop="gnome",
        override=None,
        backends={},
        capabilities={"agent": {"ok": True, "backend": "builtin"}},
    )

    assert selection.to_dict() == {
        "session_type": "wayland",
        "desktop": "gnome",
        "override": None,
        "backends": {},
        "capabilities": {"agent": {"ok": True, "backend": "builtin"}},
    }


def test_capability_error_includes_backend_context():
    payload = capability_error("window_control", desktop="gnome", session_type="wayland", backend=None)

    assert payload["success"] is False
    assert payload["error"]["code"] == "unsupported_capability"
    assert payload["error"]["details"] == {
        "feature": "window_control",
        "desktop": "gnome",
        "session_type": "wayland",
        "backend": None,
    }
