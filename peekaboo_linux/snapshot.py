from __future__ import annotations

import json
import shutil
import time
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

    def save_image(self, snapshot: Snapshot, source: Path | str, name: str = "screen.png") -> Path:
        directory = self.root / snapshot.id
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / name
        shutil.copyfile(source, target)
        return target

    def list(self) -> list[Snapshot]:
        snapshots: list[Snapshot] = []
        for path in self.root.glob("*/snapshot.json"):
            try:
                snapshots.append(Snapshot.from_dict(json.loads(path.read_text(encoding="utf-8"))))
            except Exception:
                continue
        return sorted(snapshots, key=lambda snapshot: snapshot.created_at, reverse=True)

    def latest(self) -> Snapshot | None:
        snapshots = self.list()
        return snapshots[0] if snapshots else None

    def clean(self, older_than: float | None = None, ttl_seconds: float | None = None) -> list[str]:
        cutoff = older_than
        if cutoff is None and ttl_seconds is not None:
            cutoff = time.time() - ttl_seconds
        removed: list[str] = []
        for snapshot in self.list():
            if cutoff is not None and snapshot.created_at >= cutoff:
                continue
            directory = self.root / snapshot.id
            shutil.rmtree(directory, ignore_errors=True)
            removed.append(snapshot.id)
        return removed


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
