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
    "peekaboo_scroll",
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
