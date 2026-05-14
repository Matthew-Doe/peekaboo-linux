from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass

from peekaboo_linux.models import Bounds, ScreenInfo


def parse_cosmic_randr(output: str) -> list[ScreenInfo]:
    screens: list[ScreenInfo] = []
    current_id: str | None = None
    current_name: str | None = None
    position: tuple[int, int] | None = None
    size: tuple[int, int] | None = None

    def flush() -> None:
        if current_id and current_name and position and size:
            screens.append(ScreenInfo(current_id, current_name, Bounds(position[0], position[1], size[0], size[1])))

    for raw_line in output.splitlines():
        line = raw_line.strip()
        header = re.match(r'^([A-Za-z0-9-]+)\s+"([^"]+)"', line)
        if header:
            flush()
            current_id = header.group(1)
            current_name = header.group(2)
            position = None
            size = None
            continue
        if line.startswith("position:"):
            x_str, y_str = line.split(":", 1)[1].strip().split(",", 1)
            position = (int(x_str), int(y_str))
        elif line.startswith("mode:"):
            match = re.search(r"(\d+)x(\d+)", line)
            if match:
                size = (int(match.group(1)), int(match.group(2)))
    flush()
    return screens


@dataclass(frozen=True)
class CosmicRandrScreenBackend:
    binary: str = "cosmic-randr"

    @classmethod
    def auto(cls) -> "CosmicRandrScreenBackend | None":
        binary = shutil.which("cosmic-randr")
        return cls(binary=binary) if binary else None

    def list_screens(self) -> list[ScreenInfo]:
        completed = subprocess.run([self.binary, "list"], check=True, capture_output=True, text=True)
        return parse_cosmic_randr(completed.stdout)

