import test from "node:test";
import assert from "node:assert/strict";
import { buildPeekabooCommand, buildPeekabooEnv, toolDefinitions } from "../mcp/tools.js";

test("tool definitions include MVP surface", () => {
  const names = toolDefinitions.map((tool) => tool.name);

  assert.deepEqual(names, [
    "peekaboo_screenshot",
    "peekaboo_see",
    "peekaboo_click",
    "peekaboo_type",
    "peekaboo_hotkey",
    "peekaboo_press",
    "peekaboo_move",
    "peekaboo_drag",
    "peekaboo_swipe",
    "peekaboo_scroll",
    "peekaboo_set_value",
    "peekaboo_perform_action",
    "peekaboo_clean",
    "peekaboo_app",
    "peekaboo_window",
    "peekaboo_space",
    "peekaboo_menu",
    "peekaboo_dialog",
    "peekaboo_config",
    "peekaboo_run",
    "peekaboo_agent",
    "peekaboo_tools",
    "peekaboo_completions",
    "peekaboo_mcp_serve",
    "peekaboo_gnome_extension",
    "peekaboo_list_apps",
    "peekaboo_list_windows",
    "peekaboo_permissions",
  ]);
});

test("screenshot command maps to CLI image", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_screenshot", { path: "-" }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "image",
    "--mode",
    "screen",
    "--path",
    "-",
    "--json",
  ]);
});

test("click command maps element target", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_click", { on: "Save" }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "click",
    "--on",
    "Save",
    "--json",
  ]);
});

test("click command maps absolute coordinates", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_click", { x: 552, y: 1410 }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "click",
    "--x",
    "552",
    "--y",
    "1410",
    "--json",
  ]);
});

test("see command maps to CLI see", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_see"), ["python3", "-m", "peekaboo_linux.cli", "see", "--json"]);
});

test("click command maps snapshot id before json flag", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_click", { on: "Save", snapshot_id: "snapshot-1" }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "click",
    "--on",
    "Save",
    "--snapshot-id",
    "snapshot-1",
    "--json",
  ]);
});

test("type command maps text argument", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_type", { text: "hello" }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "type",
    "hello",
    "--json",
  ]);
});

test("hotkey command maps key list", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_hotkey", { keys: ["ctrl", "l"] }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "hotkey",
    "ctrl",
    "l",
    "--json",
  ]);
});

test("press command maps key list", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_press", { keys: ["enter"] }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "press",
    "enter",
    "--json",
  ]);
});

test("move command maps coordinates", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_move", { x: 10, y: 20 }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "move",
    "--x",
    "10",
    "--y",
    "20",
    "--json",
  ]);
});

test("drag command maps points", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_drag", { from: "1,2", to: "30,40" }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "drag",
    "--from",
    "1,2",
    "--to",
    "30,40",
    "--json",
  ]);
});

test("set value command maps element target", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_set_value", { on: "Name", value: "Matthew" }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "set-value",
    "--on",
    "Name",
    "--value",
    "Matthew",
    "--json",
  ]);
});

test("perform action command maps element action", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_perform_action", { on: "Save", action: "click" }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "perform-action",
    "--on",
    "Save",
    "--action",
    "click",
    "--json",
  ]);
});

test("app command maps subcommand and id", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_app", { command: "launch", app_id: "org.example.App" }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "app",
    "launch",
    "org.example.App",
    "--json",
  ]);
});

test("window command maps move arguments", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_window", { command: "move", window_id: "0x1", x: 10, y: 20 }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "window",
    "move",
    "0x1",
    "--x",
    "10",
    "--y",
    "20",
    "--json",
  ]);
});

test("agent command maps goal", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_agent", { goal: "inspect desktop" }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "agent",
    "--goal",
    "inspect desktop",
    "--json",
  ]);
});

test("scroll command maps deltas with defaults", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_scroll", { dy: -3 }), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "scroll",
    "--dx",
    "0",
    "--dy",
    "-3",
    "--json",
  ]);
});

test("list apps command maps to CLI list apps", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_list_apps"), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "list",
    "apps",
    "--json",
  ]);
});

test("list windows command maps to CLI list windows", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_list_windows"), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "list",
    "windows",
    "--json",
  ]);
});

test("permissions command maps to CLI permissions status", () => {
  assert.deepEqual(buildPeekabooCommand("peekaboo_permissions"), [
    "python3",
    "-m",
    "peekaboo_linux.cli",
    "permissions",
    "status",
    "--json",
  ]);
});

test("MCP environment fills desktop session defaults", () => {
  const env = buildPeekabooEnv(
    { PYTHONPATH: "/repo" },
    {
      uid: 1000,
      existsSync: (path) => path === "/run/user/1000",
      readdirSync: (path) => (path === "/run/user/1000" ? ["wayland-1", "wayland-1.lock"] : []),
      statSync: () => ({ isSocket: () => true }),
    },
  );

  assert.equal(env.PYTHONPATH, "/repo");
  assert.equal(env.XDG_RUNTIME_DIR, "/run/user/1000");
  assert.equal(env.DBUS_SESSION_BUS_ADDRESS, "unix:path=/run/user/1000/bus");
  assert.equal(env.WAYLAND_DISPLAY, "wayland-1");
  assert.equal(env.XDG_CURRENT_DESKTOP, "COSMIC");
  assert.equal(env.XDG_SESSION_DESKTOP, "COSMIC");
});
