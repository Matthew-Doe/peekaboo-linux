from peekaboo_linux.models import AppInfo, Bounds, CaptureResult, ScreenInfo, Snapshot, UIElement, WindowInfo
from peekaboo_linux.result import error, ok


def test_json_envelope_success():
    assert ok({"answer": 42}) == {"success": True, "data": {"answer": 42}, "error": None}


def test_json_envelope_error():
    assert error("backend_missing", "grim not found") == {
        "success": False,
        "data": None,
        "error": {"code": "backend_missing", "message": "grim not found", "details": {}},
    }


def test_bounds_center_and_element_serialization():
    element = UIElement(
        id="button-1",
        role="push button",
        label="Save",
        bounds=Bounds(10, 20, 30, 40),
        actions=["click"],
        value=None,
        children=[],
    )

    assert element.bounds.center() == (25, 40)
    assert element.to_dict()["bounds"] == {"x": 10, "y": 20, "width": 30, "height": 40}


def test_stable_contract_model_serialization():
    bounds = Bounds(1, 2, 300, 200)
    element = UIElement(id="button-1", role="push button", label="Save", bounds=bounds, actions=["click"], value="ready")
    snapshot = Snapshot(id="snapshot-1", created_at=123.5, elements=[element])

    assert CaptureResult(path="/tmp/screen.png", backend="grim", mode="screen").to_dict() == {
        "path": "/tmp/screen.png",
        "backend": "grim",
        "mode": "screen",
    }
    assert ScreenInfo(id="screen-1", name="Built-in", bounds=bounds, scale=1.5).to_dict() == {
        "id": "screen-1",
        "name": "Built-in",
        "bounds": {"x": 1, "y": 2, "width": 300, "height": 200},
        "scale": 1.5,
    }
    assert snapshot.to_dict() == {
        "id": "snapshot-1",
        "created_at": 123.5,
        "elements": [
            {
                "id": "button-1",
                "role": "push button",
                "label": "Save",
                "bounds": {"x": 1, "y": 2, "width": 300, "height": 200},
                "actions": ["click"],
                "value": "ready",
                "children": [],
                "description": "",
                "states": [],
                "parent_path": [],
            }
        ],
    }
    assert AppInfo(id="org.example.App", name="Example", pid=42).to_dict() == {
        "id": "org.example.App",
        "name": "Example",
        "pid": 42,
    }
    assert WindowInfo(id="0x1", title="Example", app="Example", bounds=bounds).to_dict() == {
        "id": "0x1",
        "title": "Example",
        "app": "Example",
        "bounds": {"x": 1, "y": 2, "width": 300, "height": 200},
    }
