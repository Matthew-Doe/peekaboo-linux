from peekaboo_linux.backends import windows
from peekaboo_linux.models import Bounds, Snapshot, UIElement


def test_list_apps_reads_desktop_files(monkeypatch, tmp_path):
    app_dir = tmp_path / "applications"
    app_dir.mkdir()
    (app_dir / "org.example.Visible.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=Visible App\nExec=visible\n",
        encoding="utf-8",
    )
    (app_dir / "org.example.Hidden.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=Hidden App\nHidden=true\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(windows, "DESKTOP_ENTRY_DIRS", [app_dir])

    apps = windows.list_apps()

    assert [app.to_dict() for app in apps] == [{"id": "org.example.Visible.desktop", "name": "Visible App", "pid": None}]


def test_list_windows_uses_atspi_on_wayland(monkeypatch):
    snapshot = Snapshot(
        id="snapshot-1",
        created_at=100.0,
        elements=[
            UIElement(
                id="application-1",
                role="application",
                label="gnome-shell",
                bounds=Bounds(0, 0, 0, 0),
                children=[
                    UIElement(
                        id="window-1-1",
                        role="window",
                        label="",
                        bounds=Bounds(0, 0, 1920, 1080),
                    )
                ],
            )
        ],
    )
    monkeypatch.setattr(windows, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(windows, "snapshot_accessibility_tree", lambda: snapshot)

    listed = windows.list_windows()

    assert [window.to_dict() for window in listed] == [
        {
            "id": "window-1-1",
            "title": "gnome-shell",
            "app": "gnome-shell",
            "bounds": {"x": 0, "y": 0, "width": 1920, "height": 1080},
        }
    ]


def test_list_windows_uses_gnome_extension_on_gnome_wayland(monkeypatch):
    class Extension:
        def ready(self):
            return True

        def list_windows(self):
            return [windows.WindowInfo(id="w1", title="Terminal", app="Terminal", bounds=Bounds(1, 2, 300, 400))]

    monkeypatch.setattr(windows, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr(windows, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(windows, "GnomeExtensionClient", lambda: Extension())

    assert [window.to_dict() for window in windows.list_windows()] == [
        {"id": "w1", "title": "Terminal", "app": "Terminal", "bounds": {"x": 1, "y": 2, "width": 300, "height": 400}}
    ]


def test_gnome_wayland_window_geometry_uses_extension(monkeypatch):
    calls = []

    class Extension:
        def ready(self):
            return True

        def move_window(self, window_id, x, y):
            calls.append(("move", window_id, x, y))

        def resize_window(self, window_id, width, height):
            calls.append(("resize", window_id, width, height))

        def set_window_bounds(self, window_id, x, y, width, height):
            calls.append(("bounds", window_id, x, y, width, height))

    monkeypatch.setattr(windows, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr(windows, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(windows, "GnomeExtensionClient", lambda: Extension())

    windows.move_window("w1", 10, 20)
    windows.resize_window("w1", 800, 600)
    windows.set_window_bounds("w1", 1, 2, 3, 4)

    assert calls == [("move", "w1", 10, 20), ("resize", "w1", 800, 600), ("bounds", "w1", 1, 2, 3, 4)]


def test_gnome_wayland_workspaces_use_extension(monkeypatch):
    class Extension:
        def ready(self):
            return True

        def list_workspaces(self):
            return [{"id": "0", "name": "Workspace 1", "current": True}]

        def switch_workspace(self, workspace_id):
            self.switched = workspace_id

    extension = Extension()
    monkeypatch.setattr(windows, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr(windows, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(windows, "GnomeExtensionClient", lambda: extension)

    assert windows.list_workspaces() == [{"id": "0", "name": "Workspace 1", "current": True}]
    windows.switch_workspace("1")
    assert extension.switched == "1"
