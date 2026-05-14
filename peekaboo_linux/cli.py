from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile

from peekaboo_linux.backends.accessibility import snapshot_accessibility_tree
from peekaboo_linux.backends.capture import CaptureManager
from peekaboo_linux.backends.input import YdotoolInputBackend
from peekaboo_linux.backends.screen import ScreenManager
from peekaboo_linux.backends.windows import list_apps, list_windows
from peekaboo_linux.models import Bounds, ScreenInfo
from peekaboo_linux.permissions import collect_permissions
from peekaboo_linux.result import error, ok
from peekaboo_linux.snapshot import SnapshotStore, resolve_element


def _print(payload: dict[str, object], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload))
    else:
        print(payload)


def _parse_bounds(value: str) -> Bounds:
    parts = [int(part.strip()) for part in value.split(",")]
    if len(parts) != 4:
        raise ValueError("Bounds must be x,y,width,height")
    return Bounds(parts[0], parts[1], parts[2], parts[3])


def _parse_point(value: str) -> tuple[int, int]:
    parts = [int(part.strip()) for part in value.split(",")]
    if len(parts) != 2:
        raise ValueError("Point must be x,y")
    return parts[0], parts[1]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="peekaboo")
    parser.add_argument("--backend", choices=["auto", "grim", "portal", "x11", "ydotool", "xdotool"], default="auto")
    subparsers = parser.add_subparsers(dest="command", required=True)

    image = subparsers.add_parser("image")
    image.add_argument("--mode", default="screen", choices=["screen", "area", "window"])
    image.add_argument("--area")
    image.add_argument("--window-id")
    image.add_argument("--path", required=True)
    image.add_argument("--json", action="store_true")

    see = subparsers.add_parser("see")
    see.add_argument("--json", action="store_true")

    click = subparsers.add_parser("click")
    click.add_argument("--on")
    click.add_argument("--snapshot-id")
    click.add_argument("--x", type=int)
    click.add_argument("--y", type=int)
    click.add_argument("--json", action="store_true")

    type_parser = subparsers.add_parser("type")
    type_parser.add_argument("text")
    type_parser.add_argument("--on")
    type_parser.add_argument("--snapshot-id")
    type_parser.add_argument("--json", action="store_true")

    hotkey = subparsers.add_parser("hotkey")
    hotkey.add_argument("keys", nargs="+")
    hotkey.add_argument("--json", action="store_true")

    press = subparsers.add_parser("press")
    press.add_argument("keys", nargs="+")
    press.add_argument("--json", action="store_true")

    move = subparsers.add_parser("move")
    move.add_argument("--x", type=int, required=True)
    move.add_argument("--y", type=int, required=True)
    move.add_argument("--json", action="store_true")

    drag = subparsers.add_parser("drag")
    drag.add_argument("--from", dest="from_point", required=True)
    drag.add_argument("--to", dest="to_point", required=True)
    drag.add_argument("--json", action="store_true")

    swipe = subparsers.add_parser("swipe")
    swipe.add_argument("--dx", type=int, default=0)
    swipe.add_argument("--dy", type=int, default=0)
    swipe.add_argument("--json", action="store_true")

    scroll = subparsers.add_parser("scroll")
    scroll.add_argument("--on")
    scroll.add_argument("--snapshot-id")
    scroll.add_argument("--dx", type=int, default=0)
    scroll.add_argument("--dy", type=int, default=0)
    scroll.add_argument("--json", action="store_true")

    set_value = subparsers.add_parser("set-value")
    set_value.add_argument("--on", required=True)
    set_value.add_argument("--value", required=True)
    set_value.add_argument("--snapshot-id")
    set_value.add_argument("--json", action="store_true")

    perform_action = subparsers.add_parser("perform-action")
    perform_action.add_argument("--on", required=True)
    perform_action.add_argument("--action", required=True)
    perform_action.add_argument("--snapshot-id")
    perform_action.add_argument("--json", action="store_true")

    clean = subparsers.add_parser("clean")
    clean.add_argument("--older-than", type=float)
    clean.add_argument("--json", action="store_true")

    list_parser = subparsers.add_parser("list")
    list_subparsers = list_parser.add_subparsers(dest="list_command", required=True)
    list_apps_parser = list_subparsers.add_parser("apps")
    list_apps_parser.add_argument("--json", action="store_true")
    list_windows_parser = list_subparsers.add_parser("windows")
    list_windows_parser.add_argument("--json", action="store_true")
    list_screens_parser = list_subparsers.add_parser("screens")
    list_screens_parser.add_argument("--json", action="store_true")

    permissions = subparsers.add_parser("permissions")
    permissions_subparsers = permissions.add_subparsers(dest="permissions_command", required=True)
    status = permissions_subparsers.add_parser("status")
    status.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    as_json = bool(getattr(args, "json", False))
    try:
        if args.command == "permissions":
            backend_override = None if args.backend == "auto" else args.backend
            _print(ok(collect_permissions(backend_override=backend_override)), as_json)
            return 0
        if args.command == "image":
            capture_path = args.path
            if args.path == "-" and as_json:
                capture_path = tempfile.NamedTemporaryFile(prefix="peekaboo-linux-", suffix=".png", delete=False).name
            area = _parse_bounds(args.area) if args.area else None
            result = CaptureManager.auto().capture(capture_path, area=area, mode=args.mode, window_id=args.window_id)
            if args.path == "-" and not as_json:
                return 0
            _print(ok(result.to_dict()), as_json)
            return 0
        if args.command == "see":
            snapshot = snapshot_accessibility_tree()
            SnapshotStore().save(snapshot)
            _print(ok(snapshot.to_dict()), as_json)
            return 0
        if args.command == "click":
            if args.x is not None or args.y is not None:
                if args.x is None or args.y is None:
                    _print(error("invalid_arguments", "Both --x and --y are required for coordinate clicks"), as_json)
                    return 2
                backend = YdotoolInputBackend.auto()
                backend.click(args.x, args.y)
                _print(ok({"clicked": {"x": args.x, "y": args.y}}), as_json)
                return 0
            if not args.on:
                _print(error("invalid_arguments", "Click requires --on or both --x and --y"), as_json)
                return 2
            if args.snapshot_id and args.on:
                element = resolve_element(SnapshotStore().load(args.snapshot_id), args.on)
                if not element:
                    _print(error("element_not_found", f"No unique element matched {args.on!r}"), as_json)
                    return 2
                x, y = element.bounds.center()
                backend = YdotoolInputBackend.auto()
                backend.click(x, y)
            _print(ok({"clicked": args.on}), as_json)
            return 0
        if args.command == "type":
            backend = YdotoolInputBackend.auto()
            if args.on:
                snapshot = SnapshotStore().load(args.snapshot_id) if args.snapshot_id else SnapshotStore().latest()
                if not snapshot:
                    _print(error("snapshot_not_found", "No snapshot is available"), as_json)
                    return 2
                element = resolve_element(snapshot, args.on)
                if not element:
                    _print(error("element_not_found", f"No unique element matched {args.on!r}"), as_json)
                    return 2
                x, y = element.bounds.center()
                backend.click(x, y)
            subprocess.run(backend.type_command(args.text), check=True)
            _print(ok({"typed": args.text, **({"on": args.on} if args.on else {})}), as_json)
            return 0
        if args.command == "hotkey":
            backend = YdotoolInputBackend.auto()
            subprocess.run(backend.hotkey_command(args.keys), check=True)
            _print(ok({"keys": args.keys}), as_json)
            return 0
        if args.command == "press":
            backend = YdotoolInputBackend.auto()
            subprocess.run(backend.press_command(args.keys), check=True)
            _print(ok({"keys": args.keys}), as_json)
            return 0
        if args.command == "move":
            backend = YdotoolInputBackend.auto()
            backend.move(args.x, args.y)
            _print(ok({"moved": {"x": args.x, "y": args.y}}), as_json)
            return 0
        if args.command == "drag":
            from_x, from_y = _parse_point(args.from_point)
            to_x, to_y = _parse_point(args.to_point)
            backend = YdotoolInputBackend.auto()
            backend.drag(from_x, from_y, to_x, to_y)
            _print(ok({"from": {"x": from_x, "y": from_y}, "to": {"x": to_x, "y": to_y}}), as_json)
            return 0
        if args.command == "swipe":
            backend = YdotoolInputBackend.auto()
            subprocess.run(backend.swipe_command(args.dx, args.dy), check=True)
            _print(ok({"dx": args.dx, "dy": args.dy}), as_json)
            return 0
        if args.command == "scroll":
            backend = YdotoolInputBackend.auto()
            if args.on:
                snapshot = SnapshotStore().load(args.snapshot_id) if args.snapshot_id else SnapshotStore().latest()
                if not snapshot:
                    _print(error("snapshot_not_found", "No snapshot is available"), as_json)
                    return 2
                element = resolve_element(snapshot, args.on)
                if not element:
                    _print(error("element_not_found", f"No unique element matched {args.on!r}"), as_json)
                    return 2
                x, y = element.bounds.center()
                backend.move(x, y)
            subprocess.run(backend.scroll_command(args.dx, args.dy), check=True)
            _print(ok({"dx": args.dx, "dy": args.dy, **({"on": args.on} if args.on else {})}), as_json)
            return 0
        if args.command == "set-value":
            snapshot = SnapshotStore().load(args.snapshot_id) if args.snapshot_id else SnapshotStore().latest()
            if not snapshot:
                _print(error("snapshot_not_found", "No snapshot is available"), as_json)
                return 2
            element = resolve_element(snapshot, args.on)
            if not element:
                _print(error("element_not_found", f"No unique element matched {args.on!r}"), as_json)
                return 2
            backend = YdotoolInputBackend.auto()
            x, y = element.bounds.center()
            backend.click(x, y)
            subprocess.run(backend.type_command(args.value), check=True)
            _print(ok({"set": args.value, "on": args.on}), as_json)
            return 0
        if args.command == "perform-action":
            snapshot = SnapshotStore().load(args.snapshot_id) if args.snapshot_id else SnapshotStore().latest()
            if not snapshot:
                _print(error("snapshot_not_found", "No snapshot is available"), as_json)
                return 2
            element = resolve_element(snapshot, args.on)
            if not element:
                _print(error("element_not_found", f"No unique element matched {args.on!r}"), as_json)
                return 2
            if args.action not in element.actions:
                _print(error("unsupported_action", f"{args.action!r} is not available on {args.on!r}"), as_json)
                return 2
            _print(ok({"performed": args.action, "on": args.on}), as_json)
            return 0
        if args.command == "clean":
            _print(ok({"removed": SnapshotStore().clean(older_than=args.older_than)}), as_json)
            return 0
        if args.command == "list" and args.list_command == "apps":
            _print(ok({"apps": [app.to_dict() for app in list_apps()]}), as_json)
            return 0
        if args.command == "list" and args.list_command == "windows":
            _print(ok({"windows": [window.to_dict() for window in list_windows()]}), as_json)
            return 0
        if args.command == "list" and args.list_command == "screens":
            _print(ok({"screens": [screen.to_dict() for screen in ScreenManager.auto().list_screens()]}), as_json)
            return 0
    except Exception as exc:  # noqa: BLE001
        _print(error("command_failed", str(exc)), as_json)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
