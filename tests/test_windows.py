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
