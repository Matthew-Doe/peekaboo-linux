from __future__ import annotations

from contextlib import contextmanager
import ast
import os
import socket
import subprocess
from pathlib import Path
import time
import uuid

from peekaboo_linux.models import Bounds, Snapshot, UIElement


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
        return _query_atspi_bus_address()
    atspi_dir = root / "at-spi"
    sockets = sorted(atspi_dir.glob("bus_*"))
    for socket_path in reversed(sockets):
        address = f"unix:path={socket_path}"
        if _address_connectable(address):
            return address
    return _query_atspi_bus_address()


def _address_connectable(address: str | None) -> bool:
    if not address or not address.startswith("unix:path="):
        return False
    path = address.removeprefix("unix:path=")
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(0.2)
            client.connect(path)
    except OSError:
        return False
    return True


def _query_atspi_bus_address() -> str | None:
    try:
        result = subprocess.run(
            [
                "gdbus",
                "call",
                "--session",
                "--dest",
                "org.a11y.Bus",
                "--object-path",
                "/org/a11y/bus",
                "--method",
                "org.a11y.Bus.GetAddress",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        parsed = ast.literal_eval(result.stdout.strip())
    except Exception:
        return None
    if isinstance(parsed, tuple) and parsed and isinstance(parsed[0], str):
        return parsed[0]
    return None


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


def _description(accessible) -> str:
    if hasattr(accessible, "description"):
        return getattr(accessible, "description") or ""
    if hasattr(accessible, "get_description"):
        return accessible.get_description() or ""
    return ""


def _actions(accessible) -> list[str]:
    actions = getattr(accessible, "actions", None)
    if isinstance(actions, list):
        return [str(action) for action in actions]
    return []


def _value(accessible) -> str | None:
    value = getattr(accessible, "value", None)
    return None if value is None else str(value)


def _states(accessible) -> list[str]:
    states = getattr(accessible, "states", None)
    if isinstance(states, list):
        return [str(state) for state in states]
    return []


def _bounds(accessible) -> Bounds:
    bounds = getattr(accessible, "bounds", None)
    if isinstance(bounds, Bounds):
        return bounds
    if isinstance(bounds, dict):
        return Bounds.from_dict(bounds)
    return Bounds(0, 0, 0, 0)


def _role_prefix(role: str) -> str:
    return "-".join(role.lower().replace("_", " ").split()) or "element"


def _snapshot_element(accessible, index_path: list[int], parent_path: list[str]) -> UIElement:
    element_id = f"{_role_prefix(_role(accessible))}-{'-'.join(str(index) for index in index_path)}"
    children = [
        _snapshot_element(child, [*index_path, child_index + 1], [*parent_path, element_id])
        for child_index in range(_child_count(accessible))
        if (child := _child_at(accessible, child_index)) is not None
    ]
    return UIElement(
        id=element_id,
        role=_role(accessible),
        label=_name(accessible),
        bounds=_bounds(accessible),
        actions=_actions(accessible),
        value=_value(accessible),
        children=children,
        description=_description(accessible),
        states=_states(accessible),
        parent_path=parent_path,
    )


def snapshot_from_accessible(desktop, snapshot_id: str | None = None, created_at: float | None = None) -> Snapshot:
    return Snapshot(
        id=snapshot_id or f"snapshot-{uuid.uuid4().hex}",
        created_at=time.time() if created_at is None else created_at,
        elements=[
            _snapshot_element(app, [index + 1], [])
            for index in range(_child_count(desktop))
            if (app := _child_at(desktop, index)) is not None
        ],
    )


def snapshot_accessibility_tree() -> Snapshot:
    with suppress_native_stderr():
        desktop = get_accessibility_desktop()
        return snapshot_from_accessible(desktop)


def _parse_index_path(element_id: str) -> list[int]:
    parts = element_id.split("-")
    indices = []
    for part in reversed(parts):
        if part.isdigit():
            indices.append(int(part))
        else:
            break
    return list(reversed(indices))


def _accessible_by_index_path(desktop, index_path: list[int]):
    current = desktop
    for index in index_path:
        current = _child_at(current, index - 1)
        if current is None:
            return None
    return current


def focus_atspi_element(element_id: str) -> bool:
    with suppress_native_stderr():
        desktop = get_accessibility_desktop()
        index_path = _parse_index_path(element_id)
        if not index_path:
            return False
        accessible = _accessible_by_index_path(desktop, index_path)
        if not accessible:
            return False
        if hasattr(accessible, "get_component"):
            try:
                comp = accessible.get_component()
                if comp:
                    return bool(comp.grab_focus())
            except Exception:
                pass
        if hasattr(accessible, "queryComponent"):
            try:
                comp = accessible.queryComponent()
                if comp:
                    return bool(comp.grabFocus())
            except Exception:
                pass
        return False


def close_atspi_element(element_id: str) -> bool:
    with suppress_native_stderr():
        desktop = get_accessibility_desktop()
        index_path = _parse_index_path(element_id)
        if not index_path:
            return False
        accessible = _accessible_by_index_path(desktop, index_path)
        if not accessible:
            return False
        
        def _try_action(acc, action_name: str) -> bool:
            try:
                action = acc.get_action() if hasattr(acc, "get_action") else getattr(acc, "queryAction", lambda: None)()
                if action:
                    for i in range(action.get_n_actions() if hasattr(action, "get_n_actions") else getattr(action, "nActions", 0)):
                        name = action.get_action_name(i) if hasattr(action, "get_action_name") else action.getActionName(i)
                        if name.lower() == action_name.lower():
                            if hasattr(action, "do_action"):
                                return bool(action.do_action(i))
                            return bool(action.doAction(i))
            except Exception:
                pass
            return False
            
        if _try_action(accessible, "close"):
            return True
            
        return False
