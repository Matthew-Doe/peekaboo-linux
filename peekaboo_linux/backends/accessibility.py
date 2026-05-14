from __future__ import annotations

from contextlib import contextmanager
import os
import socket
from pathlib import Path
import time
import uuid

from peekaboo_linux.models import Snapshot


@contextmanager
def suppress_native_stderr():
    saved_stderr = os.dup(2)
    try:
        with open(os.devnull, "wb") as devnull:
            os.dup2(devnull.fileno(), 2)
            yield
    finally:
        os.dup2(saved_stderr, 2)
        os.close(saved_stderr)


def discover_atspi_bus_address(runtime_dir: str | Path | None = None) -> str | None:
    root = Path(runtime_dir or os.environ.get("XDG_RUNTIME_DIR", ""))
    if not root:
        return None
    atspi_dir = root / "at-spi"
    sockets = sorted(atspi_dir.glob("bus_*"))
    if not sockets:
        return None
    return f"unix:path={sockets[-1]}"


def ensure_atspi_bus_address() -> str | None:
    current = os.environ.get("AT_SPI_BUS_ADDRESS")
    if current:
        return current
    discovered = discover_atspi_bus_address()
    if discovered:
        os.environ["AT_SPI_BUS_ADDRESS"] = discovered
    return discovered


def assert_atspi_bus_connectable(address: str | None) -> None:
    if not address or not address.startswith("unix:path="):
        return
    path = address.removeprefix("unix:path=")
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.connect(path)
    except OSError as exc:
        raise RuntimeError(f"Cannot connect to AT-SPI bus at {path}: {exc}") from exc


def get_accessibility_desktop():
    assert_atspi_bus_connectable(ensure_atspi_bus_address())
    try:
        import pyatspi  # type: ignore

        with suppress_native_stderr():
            return pyatspi.Registry.getDesktop(0)
    except Exception:
        pass

    try:
        import gi  # type: ignore

        gi.require_version("Atspi", "2.0")
        from gi.repository import Atspi  # type: ignore

        with suppress_native_stderr():
            return Atspi.get_desktop(0)
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("No AT-SPI Python binding is available; install pyatspi or PyGObject Atspi support") from exc


def _child_count(accessible) -> int:
    if hasattr(accessible, "childCount"):
        return int(accessible.childCount)
    if hasattr(accessible, "get_child_count"):
        return int(accessible.get_child_count())
    return 0


def _child_at(accessible, index: int):
    if hasattr(accessible, "getChildAtIndex"):
        return accessible.getChildAtIndex(index)
    if hasattr(accessible, "get_child_at_index"):
        return accessible.get_child_at_index(index)
    return None


def _name(accessible) -> str:
    if hasattr(accessible, "name"):
        return getattr(accessible, "name") or ""
    if hasattr(accessible, "get_name"):
        return accessible.get_name() or ""
    return ""


def _role(accessible) -> str:
    if hasattr(accessible, "getRoleName"):
        return accessible.getRoleName() or "application"
    if hasattr(accessible, "get_role_name"):
        return accessible.get_role_name() or "application"
    return "application"


def snapshot_accessibility_tree() -> Snapshot:
    elements = []
    with suppress_native_stderr():
        desktop = get_accessibility_desktop()
        for index in range(_child_count(desktop)):
            app = _child_at(desktop, index)
            if app is None:
                continue
            elements.append({"id": f"app-{index}", "role": _role(app), "label": _name(app), "bounds": {"x": 0, "y": 0, "width": 0, "height": 0}, "actions": [], "value": None, "children": []})
    from peekaboo_linux.models import UIElement

    return Snapshot(
        id=f"snapshot-{uuid.uuid4().hex}",
        created_at=time.time(),
        elements=[UIElement.from_dict(element) for element in elements],
    )
