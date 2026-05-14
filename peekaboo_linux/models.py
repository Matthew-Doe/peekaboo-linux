from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Bounds:
    x: int
    y: int
    width: int
    height: int

    def center(self) -> tuple[int, int]:
        return (self.x + self.width // 2, self.y + self.height // 2)

    def to_dict(self) -> dict[str, int]:
        return {"x": self.x, "y": self.y, "width": self.width, "height": self.height}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Bounds":
        return cls(int(data["x"]), int(data["y"]), int(data["width"]), int(data["height"]))


@dataclass(frozen=True)
class ScreenInfo:
    id: str
    name: str
    bounds: Bounds
    scale: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "bounds": self.bounds.to_dict(), "scale": self.scale}


@dataclass(frozen=True)
class CaptureResult:
    path: str
    backend: str
    mode: str = "screen"

    def to_dict(self) -> dict[str, str]:
        return {"path": self.path, "backend": self.backend, "mode": self.mode}


@dataclass(frozen=True)
class UIElement:
    id: str
    role: str
    label: str
    bounds: Bounds
    actions: list[str] = field(default_factory=list)
    value: str | None = None
    children: list["UIElement"] = field(default_factory=list)
    description: str = ""
    states: list[str] = field(default_factory=list)
    parent_path: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "role": self.role,
            "label": self.label,
            "bounds": self.bounds.to_dict(),
            "actions": self.actions,
            "value": self.value,
            "children": [child.to_dict() for child in self.children],
            "description": self.description,
            "states": self.states,
            "parent_path": self.parent_path,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "UIElement":
        return cls(
            id=str(data["id"]),
            role=str(data.get("role", "")),
            label=str(data.get("label", "")),
            bounds=Bounds.from_dict(data["bounds"]),
            actions=list(data.get("actions", [])),
            value=data.get("value"),
            children=[cls.from_dict(child) for child in data.get("children", [])],
            description=str(data.get("description", "")),
            states=list(data.get("states", [])),
            parent_path=list(data.get("parent_path", [])),
        )


@dataclass(frozen=True)
class Snapshot:
    id: str
    created_at: float
    elements: list[UIElement]

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "created_at": self.created_at, "elements": [element.to_dict() for element in self.elements]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Snapshot":
        return cls(
            id=str(data["id"]),
            created_at=float(data["created_at"]),
            elements=[UIElement.from_dict(element) for element in data.get("elements", [])],
        )


@dataclass(frozen=True)
class AppInfo:
    id: str
    name: str
    pid: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "pid": self.pid}


@dataclass(frozen=True)
class WindowInfo:
    id: str
    title: str
    app: str
    bounds: Bounds | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "title": self.title, "app": self.app, "bounds": self.bounds.to_dict() if self.bounds else None}
