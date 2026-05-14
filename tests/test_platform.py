from peekaboo_linux.platform import detect_desktop, detect_session_type


def test_detect_session_type_prefers_xdg_session_type(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-1")
    monkeypatch.setenv("DISPLAY", ":1")

    assert detect_session_type() == "wayland"


def test_detect_session_type_falls_back_to_display_env(monkeypatch):
    monkeypatch.delenv("XDG_SESSION_TYPE", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setenv("DISPLAY", ":1")

    assert detect_session_type() == "x11"


def test_detect_desktop_normalizes_known_desktops(monkeypatch):
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "ubuntu:GNOME")

    assert detect_desktop() == "gnome"


def test_detect_desktop_defaults_to_generic(monkeypatch):
    monkeypatch.delenv("XDG_CURRENT_DESKTOP", raising=False)
    monkeypatch.delenv("XDG_SESSION_DESKTOP", raising=False)

    assert detect_desktop() == "generic"
