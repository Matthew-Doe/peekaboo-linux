from peekaboo_linux.models import Bounds, UIElement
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

