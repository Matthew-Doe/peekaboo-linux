import test from "node:test";
import assert from "node:assert/strict";
import { buildPeekabooCommand, toolDefinitions } from "../mcp/tools.js";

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
