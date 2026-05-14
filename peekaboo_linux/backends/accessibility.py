from __future__ import annotations

import time
import uuid

from peekaboo_linux.models import Snapshot


def snapshot_accessibility_tree() -> Snapshot:
    try:
        import pyatspi  # type: ignore
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("pyatspi is not available") from exc

    desktop = pyatspi.Registry.getDesktop(0)
    elements = []
    for index in range(desktop.childCount):
        app = desktop.getChildAtIndex(index)
        name = getattr(app, "name", "") or ""
        role = app.getRoleName() if hasattr(app, "getRoleName") else "application"
        elements.append({"id": f"app-{index}", "role": role, "label": name, "bounds": {"x": 0, "y": 0, "width": 0, "height": 0}, "actions": [], "value": None, "children": []})
    from peekaboo_linux.models import UIElement

    return Snapshot(
        id=f"snapshot-{uuid.uuid4().hex}",
        created_at=time.time(),
        elements=[UIElement.from_dict(element) for element in elements],
    )

