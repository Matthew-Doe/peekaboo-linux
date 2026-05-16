from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile

from peekaboo_linux.backends.accessibility import snapshot_accessibility_tree
from peekaboo_linux.backends.capture import CaptureError, CaptureManager
from peekaboo_linux.backends.gnome_extension import (
    ElementNotFoundError,
    UnsupportedCapabilityError,
    disable_gnome_extension,
    enable_gnome_extension,
    gnome_extension_status,
    install_gnome_extension,
)
from peekaboo_linux.backends.input import YdotoolInputBackend
from peekaboo_linux.backends.registry import capability_error
from peekaboo_linux.backends.screen import ScreenManager
from peekaboo_linux.backends.windows import (
    close_window,
    focus_window,
    launch_app,
    list_apps,
    list_windows,
    list_workspaces,
    move_window,
    quit_app,
    resize_window,
    set_window_bounds,
    switch_app,
    switch_workspace,
)
from peekaboo_linux.config import default_config_path, load_config, provider_names
from peekaboo_linux.models import Bounds, ScreenInfo
from peekaboo_linux.permissions import collect_permissions, setup_gnome_input_permissions
from peekaboo_linux.platform import detect_desktop, detect_session_type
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


def _flatten_elements(elements):
    flattened = []
    for element in elements:
        flattened.append(element)
        flattened.extend(_flatten_elements(element.children))
    return flattened


def _snapshot_elements_by_role(role: str):
    snapshot = SnapshotStore().latest()
    if not snapshot:
        return []
    return [element for element in _flatten_elements(snapshot.elements) if role in element.role.lower()]


def _input_backend_or_none(as_json: bool):
    from peekaboo_linux.backends.input import InputManager
    backend = InputManager.auto()
    if not backend.ready().ok:
        _print(capability_error("input", detect_desktop(), detect_session_type(), None), as_json)
        return None
    return backend


def _run_input_action(action, as_json: bool) -> bool:
    try:
        action()
    except (FileNotFoundError, RuntimeError, subprocess.CalledProcessError):
        _print(capability_error("input", detect_desktop(), detect_session_type(), None), as_json)
        return False
    return True


def _is_unavailable_capture_error(exc: CaptureError) -> bool:
    message = str(exc)
    return (
        "not implemented" in message
        or "org.freedesktop.portal.Screenshot" in message
        or "UnknownMethod" in message
    )


TOOL_NAMES = [
    "image",
    "see",
    "click",
    "type",
    "hotkey",
    "press",
    "move",
    "drag",
    "swipe",
    "scroll",
    "set-value",
    "perform-action",
    "clean",
    "list",
    "app",
    "window",
    "menu",
    "dialog",
    "space",
    "permissions",
    "config",
    "run",
    "agent",
    "tools",
    "completions",
    "mcp",
    "gnome-extension",
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="peekaboo")
    parser.add_argument(
        "--backend",
        choices=["auto", "cosmic-screenshot", "grim", "portal", "xdg-desktop-portal", "x11", "gnome-remote-desktop", "ydotool", "xdotool"],
        default="auto",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    image = subparsers.add_parser("image")
    image.add_argument("--mode", default="screen", choices=["screen", "area", "window"])
    image.add_argument("--area")
    image.add_argument("--window-id")
    image.add_argument("--path", required=True)
    image.add_argument("--analyze", action="store_true")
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

    app = subparsers.add_parser("app")
    app_subparsers = app.add_subparsers(dest="app_command", required=True)
    for command in ("launch", "switch", "quit", "relaunch"):
        parser_for_command = app_subparsers.add_parser(command)
        parser_for_command.add_argument("app_id")
        parser_for_command.add_argument("--json", action="store_true")
    app_list = app_subparsers.add_parser("list")
    app_list.add_argument("--json", action="store_true")

    window = subparsers.add_parser("window")
    window_subparsers = window.add_subparsers(dest="window_command", required=True)
    for command in ("focus", "close"):
        parser_for_command = window_subparsers.add_parser(command)
        parser_for_command.add_argument("window_id")
        parser_for_command.add_argument("--json", action="store_true")
    window_move = window_subparsers.add_parser("move")
    window_move.add_argument("window_id")
    window_move.add_argument("--x", type=int, required=True)
    window_move.add_argument("--y", type=int, required=True)
    window_move.add_argument("--json", action="store_true")
    window_resize = window_subparsers.add_parser("resize")
    window_resize.add_argument("window_id")
    window_resize.add_argument("--width", type=int, required=True)
    window_resize.add_argument("--height", type=int, required=True)
    window_resize.add_argument("--json", action="store_true")
    window_bounds = window_subparsers.add_parser("set-bounds")
    window_bounds.add_argument("window_id")
    window_bounds.add_argument("--bounds", required=True)
    window_bounds.add_argument("--json", action="store_true")
    window_list = window_subparsers.add_parser("list")
    window_list.add_argument("--json", action="store_true")

    space = subparsers.add_parser("space")
    space_subparsers = space.add_subparsers(dest="space_command", required=True)
    space_list = space_subparsers.add_parser("list")
    space_list.add_argument("--json", action="store_true")
    space_switch = space_subparsers.add_parser("switch")
    space_switch.add_argument("workspace_id")
    space_switch.add_argument("--json", action="store_true")

    menu = subparsers.add_parser("menu")
    menu_subparsers = menu.add_subparsers(dest="menu_command", required=True)
    menu_list = menu_subparsers.add_parser("list")
    menu_list.add_argument("--json", action="store_true")

    dialog = subparsers.add_parser("dialog")
    dialog_subparsers = dialog.add_subparsers(dest="dialog_command", required=True)
    dialog_list = dialog_subparsers.add_parser("list")
    dialog_list.add_argument("--json", action="store_true")

    config = subparsers.add_parser("config")
    config_subparsers = config.add_subparsers(dest="config_command", required=True)
    config_show = config_subparsers.add_parser("show")
    config_show.add_argument("--json", action="store_true")

    run = subparsers.add_parser("run")
    run.add_argument("script")
    run.add_argument("--json", action="store_true")

    agent = subparsers.add_parser("agent")
    agent.add_argument("--goal", default="")
    agent.add_argument("--json", action="store_true")

    tools = subparsers.add_parser("tools")
    tools.add_argument("--json", action="store_true")

    completions = subparsers.add_parser("completions")
    completions.add_argument("shell", choices=["bash", "zsh", "fish"])
    completions.add_argument("--json", action="store_true")

    mcp = subparsers.add_parser("mcp")
    mcp_subparsers = mcp.add_subparsers(dest="mcp_command", required=True)
    mcp_serve = mcp_subparsers.add_parser("serve")
    mcp_serve.add_argument("--json", action="store_true")

    gnome_extension = subparsers.add_parser("gnome-extension")
    gnome_extension_subparsers = gnome_extension.add_subparsers(dest="gnome_extension_command", required=True)
    for command in ("install", "enable", "disable"):
        parser_for_command = gnome_extension_subparsers.add_parser(command)
        parser_for_command.add_argument("--json", action="store_true")
    gnome_extension_status = gnome_extension_subparsers.add_parser("status")
    gnome_extension_status.add_argument("--json", action="store_true")

    permissions = subparsers.add_parser("permissions")
    permissions_subparsers = permissions.add_subparsers(dest="permissions_command", required=True)
    status = permissions_subparsers.add_parser("status")
    status.add_argument("--json", action="store_true")
    setup = permissions_subparsers.add_parser("setup")
    setup.add_argument("setup_target", choices=["gnome-input"])
    setup.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    as_json = bool(getattr(args, "json", False))
    try:
        if args.command == "permissions":
            if args.permissions_command == "setup":
                _print(ok(setup_gnome_input_permissions()), as_json)
                return 0
            backend_override = None if args.backend == "auto" else args.backend
            _print(ok(collect_permissions(backend_override=backend_override)), as_json)
            return 0
        if args.command == "image":
            capture_path = args.path
            if args.path == "-" and as_json:
                capture_path = tempfile.NamedTemporaryFile(prefix="peekaboo-linux-", suffix=".png", delete=False).name
            area = _parse_bounds(args.area) if args.area else None
            try:
                result = CaptureManager.auto().capture(capture_path, area=area, mode=args.mode, window_id=args.window_id)
            except CaptureError as exc:
                if _is_unavailable_capture_error(exc):
                    _print(capability_error("screenshot", detect_desktop(), detect_session_type(), None), as_json)
                    return 2
                raise
            if args.path == "-" and not as_json:
                return 0
            data = result.to_dict()
            if args.analyze:
                config = load_config()
                data["analysis"] = {"providers": provider_names(config), "status": "not_configured"}
            _print(ok(data), as_json)
            return 0
        if args.command == "see":
            snapshot = snapshot_accessibility_tree()
            SnapshotStore().save(snapshot)
            _print(ok(snapshot.to_dict()), as_json)
            return 0
        if args.command == "click":
            if args.x is None and args.y is None and not args.on:
                _print(error("invalid_arguments", "Click requires --on or both --x and --y"), as_json)
                return 2
            if args.x is not None or args.y is not None:
                if args.x is None or args.y is None:
                    _print(error("invalid_arguments", "Both --x and --y are required for coordinate clicks"), as_json)
                    return 2
                backend = _input_backend_or_none(as_json)
                if backend is None:
                    return 2
                if not _run_input_action(lambda: backend.click(args.x, args.y), as_json):
                    return 2
                _print(ok({"clicked": {"x": args.x, "y": args.y}}), as_json)
                return 0
            snapshot = SnapshotStore().load(args.snapshot_id) if args.snapshot_id else SnapshotStore().latest()
            if not snapshot:
                _print(error("snapshot_not_found", "No snapshot is available"), as_json)
                return 2
            element = resolve_element(snapshot, args.on)
            if not element:
                _print(error("element_not_found", f"No unique element matched {args.on!r}"), as_json)
                return 2
            x, y = element.bounds.center()
            backend = _input_backend_or_none(as_json)
            if backend is None:
                return 2
            if not _run_input_action(lambda: backend.click(x, y), as_json):
                return 2
            _print(ok({"clicked": args.on}), as_json)
            return 0
        if args.command == "type":
            backend = _input_backend_or_none(as_json)
            if backend is None:
                return 2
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
                if not _run_input_action(lambda: backend.click(x, y), as_json):
                    return 2
            if not _run_input_action(lambda: backend.type(args.text), as_json):
                return 2
            _print(ok({"typed": args.text, **({"on": args.on} if args.on else {})}), as_json)
            return 0
        if args.command == "hotkey":
            backend = _input_backend_or_none(as_json)
            if backend is None:
                return 2
            if not _run_input_action(lambda: backend.hotkey(args.keys), as_json):
                return 2
            _print(ok({"keys": args.keys}), as_json)
            return 0
        if args.command == "press":
            backend = _input_backend_or_none(as_json)
            if backend is None:
                return 2
            if not _run_input_action(lambda: backend.press(args.keys), as_json):
                return 2
            _print(ok({"keys": args.keys}), as_json)
            return 0
        if args.command == "move":
            backend = _input_backend_or_none(as_json)
            if backend is None:
                return 2
            if not _run_input_action(lambda: backend.move(args.x, args.y), as_json):
                return 2
            _print(ok({"moved": {"x": args.x, "y": args.y}}), as_json)
            return 0
        if args.command == "drag":
            from_x, from_y = _parse_point(args.from_point)
            to_x, to_y = _parse_point(args.to_point)
            backend = _input_backend_or_none(as_json)
            if backend is None:
                return 2
            if not _run_input_action(lambda: backend.drag(from_x, from_y, to_x, to_y), as_json):
                return 2
            _print(ok({"from": {"x": from_x, "y": from_y}, "to": {"x": to_x, "y": to_y}}), as_json)
            return 0
        if args.command == "swipe":
            backend = _input_backend_or_none(as_json)
            if backend is None:
                return 2
            if not _run_input_action(lambda: backend.swipe(args.dx, args.dy), as_json):
                return 2
            _print(ok({"dx": args.dx, "dy": args.dy}), as_json)
            return 0
        if args.command == "scroll":
            backend = _input_backend_or_none(as_json)
            if backend is None:
                return 2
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
                if not _run_input_action(lambda: backend.move(x, y), as_json):
                    return 2
            if not _run_input_action(lambda: backend.scroll(args.dx, args.dy), as_json):
                return 2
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
            backend = _input_backend_or_none(as_json)
            if backend is None:
                return 2
            x, y = element.bounds.center()
            if not _run_input_action(lambda: backend.click(x, y), as_json):
                return 2
            if not _run_input_action(lambda: backend.type(args.value), as_json):
                return 2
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
        if args.command == "app":
            if args.app_command == "list":
                _print(ok({"apps": [app.to_dict() for app in list_apps()]}), as_json)
                return 0
            if args.app_command == "launch":
                launch_app(args.app_id)
                _print(ok({"launched": args.app_id}), as_json)
                return 0
            if detect_session_type() != "x11":
                _print(capability_error("app_control", detect_desktop(), detect_session_type(), None), as_json)
                return 2
            if args.app_command == "switch":
                switch_app(args.app_id)
                _print(ok({"switched": args.app_id}), as_json)
                return 0
            if args.app_command == "quit":
                quit_app(args.app_id)
                _print(ok({"quit": args.app_id}), as_json)
                return 0
            if args.app_command == "relaunch":
                quit_app(args.app_id)
                launch_app(args.app_id)
                _print(ok({"relaunched": args.app_id}), as_json)
                return 0
        if args.command == "window":
            if args.window_command == "list":
                _print(ok({"windows": [window.to_dict() for window in list_windows()]}), as_json)
                return 0
            if args.window_command == "focus":
                try:
                    focus_window(args.window_id)
                except ElementNotFoundError as exc:
                    _print(error("element_not_found", str(exc)), as_json)
                    return 2
                except RuntimeError as exc:
                    if "AT-SPI window" in str(exc):
                        _print(error("element_not_found", str(exc)), as_json)
                        return 2
                    raise
                _print(ok({"focused": args.window_id}), as_json)
                return 0
            if args.window_command == "close":
                try:
                    close_window(args.window_id)
                except ElementNotFoundError as exc:
                    _print(error("element_not_found", str(exc)), as_json)
                    return 2
                except RuntimeError as exc:
                    if "AT-SPI window" in str(exc):
                        _print(error("element_not_found", str(exc)), as_json)
                        return 2
                    raise
                _print(ok({"closed": args.window_id}), as_json)
                return 0
            if args.window_command == "move":
                try:
                    move_window(args.window_id, args.x, args.y)
                except UnsupportedCapabilityError:
                    _print(capability_error("window_control", detect_desktop(), detect_session_type(), None), as_json)
                    return 2
                _print(ok({"moved": args.window_id, "x": args.x, "y": args.y}), as_json)
                return 0
            if args.window_command == "resize":
                try:
                    resize_window(args.window_id, args.width, args.height)
                except UnsupportedCapabilityError:
                    _print(capability_error("window_control", detect_desktop(), detect_session_type(), None), as_json)
                    return 2
                _print(ok({"resized": args.window_id, "width": args.width, "height": args.height}), as_json)
                return 0
            if args.window_command == "set-bounds":
                bounds = _parse_bounds(args.bounds)
                try:
                    set_window_bounds(args.window_id, bounds.x, bounds.y, bounds.width, bounds.height)
                except UnsupportedCapabilityError:
                    _print(capability_error("window_control", detect_desktop(), detect_session_type(), None), as_json)
                    return 2
                _print(ok({"bounds": bounds.to_dict(), "window_id": args.window_id}), as_json)
                return 0
        if args.command == "space":
            if args.space_command == "list":
                try:
                    spaces = list_workspaces()
                except UnsupportedCapabilityError:
                    _print(capability_error("workspaces", detect_desktop(), detect_session_type(), None), as_json)
                    return 2
                _print(ok({"spaces": spaces}), as_json)
                return 0
            if args.space_command == "switch":
                try:
                    switch_workspace(args.workspace_id)
                except UnsupportedCapabilityError:
                    _print(capability_error("workspaces", detect_desktop(), detect_session_type(), None), as_json)
                    return 2
                _print(ok({"switched": args.workspace_id}), as_json)
                return 0
        if args.command == "menu" and args.menu_command == "list":
            _print(ok({"menus": [element.to_dict() for element in _snapshot_elements_by_role("menu")]}), as_json)
            return 0
        if args.command == "dialog" and args.dialog_command == "list":
            _print(ok({"dialogs": [element.to_dict() for element in _snapshot_elements_by_role("dialog")]}), as_json)
            return 0
        if args.command == "config" and args.config_command == "show":
            _print(ok(load_config(default_config_path())), as_json)
            return 0
        if args.command == "tools":
            _print(ok({"tools": TOOL_NAMES}), as_json)
            return 0
        if args.command == "completions":
            _print(ok({"shell": args.shell}), as_json)
            return 0
        if args.command == "run":
            commands = json.loads(open(args.script, encoding="utf-8").read())
            for command in commands:
                if not isinstance(command, list):
                    _print(error("invalid_script", "Each script entry must be a command list"), as_json)
                    return 2
            _print(ok({"commands": len(commands)}), as_json)
            return 0
        if args.command == "agent":
            _print(ok({"goal": args.goal, "permissions": collect_permissions()}), as_json)
            return 0
        if args.command == "mcp" and args.mcp_command == "serve":
            _print(ok({"server": "peekaboo-linux-mcp", "command": "peekaboo-linux-mcp"}), as_json)
            return 0
        if args.command == "gnome-extension":
            if args.gnome_extension_command == "install":
                _print(ok(install_gnome_extension()), as_json)
                return 0
            if args.gnome_extension_command == "enable":
                _print(ok(enable_gnome_extension()), as_json)
                return 0
            if args.gnome_extension_command == "disable":
                _print(ok(disable_gnome_extension()), as_json)
                return 0
            if args.gnome_extension_command == "status":
                _print(ok(gnome_extension_status()), as_json)
                return 0
            return 0
    except Exception as exc:  # noqa: BLE001
        _print(error("command_failed", str(exc)), as_json)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
