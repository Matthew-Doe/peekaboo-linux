from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from peekaboo_linux.models import Snapshot, UIElement


def default_snapshot_root() -> Path:
    return Path.home() / ".cache" / "peekaboo-linux" / "snapshots"


@dataclass(frozen=True)
class SnapshotStore:
    root: Path

    def __init__(self, root: Path | str | None = None) -> None:
        object.__setattr__(self, "root", Path(root) if root else default_snapshot_root())

    def save(self, snapshot: Snapshot) -> Path:
        directory = self.root / snapshot.id
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "snapshot.json"
        path.write_text(json.dumps(snapshot.to_dict(), indent=2), encoding="utf-8")
        return path

    def load(self, snapshot_id: str) -> Snapshot:
        path = self.root / snapshot_id / "snapshot.json"
        return Snapshot.from_dict(json.loads(path.read_text(encoding="utf-8")))


def _flatten(elements: list[UIElement]) -> list[UIElement]:
    flattened: list[UIElement] = []
    for element in elements:
        flattened.append(element)
        flattened.extend(_flatten(element.children))
    return flattened


def resolve_element(snapshot: Snapshot, target: str) -> UIElement | None:
    elements = _flatten(snapshot.elements)
    for element in elements:
        if element.id == target:
            return element
    matches = [element for element in elements if element.label == target]
    return matches[0] if len(matches) == 1 else None

