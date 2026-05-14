import { spawn } from "node:child_process";
import fs from "node:fs";

const baseCommand = ["python3", "-m", "peekaboo_linux.cli"];

export const toolDefinitions = [
  {
    name: "peekaboo_screenshot",
    description: "Capture a screen image with Peekaboo Linux.",
    inputSchema: {
      type: "object",
      properties: { path: { type: "string", default: "-" } },
    },
  },
  {
    name: "peekaboo_see",
    description: "Return an accessibility snapshot.",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "peekaboo_click",
    description: "Click an element by id or unique label.",
    inputSchema: {
      type: "object",
      properties: {
        on: { type: "string" },
        snapshot_id: { type: "string" },
        x: { type: "number" },
        y: { type: "number" },
      },
      anyOf: [{ required: ["on"] }, { required: ["x", "y"] }],
    },
  },
  {
    name: "peekaboo_type",
    description: "Type text using ydotool.",
    inputSchema: {
      type: "object",
      properties: { text: { type: "string" } },
      required: ["text"],
    },
  },
  {
    name: "peekaboo_hotkey",
    description: "Press a key combination using ydotool.",
    inputSchema: {
      type: "object",
      properties: { keys: { type: "array", items: { type: "string" } } },
      required: ["keys"],
    },
  },
  {
    name: "peekaboo_press",
    description: "Press a key or key combination.",
    inputSchema: {
      type: "object",
      properties: { keys: { type: "array", items: { type: "string" } } },
      required: ["keys"],
    },
  },
  {
    name: "peekaboo_move",
    description: "Move the pointer to absolute coordinates.",
    inputSchema: {
      type: "object",
      properties: { x: { type: "number" }, y: { type: "number" } },
      required: ["x", "y"],
    },
  },
  {
    name: "peekaboo_drag",
    description: "Drag from one coordinate to another.",
    inputSchema: {
      type: "object",
      properties: { from: { type: "string" }, to: { type: "string" } },
      required: ["from", "to"],
    },
  },
  {
    name: "peekaboo_swipe",
    description: "Swipe using wheel-style deltas.",
    inputSchema: {
      type: "object",
      properties: { dx: { type: "number", default: 0 }, dy: { type: "number", default: 0 } },
    },
  },
  {
    name: "peekaboo_scroll",
    description: "Scroll using ydotool wheel events.",
    inputSchema: {
      type: "object",
      properties: {
        dx: { type: "number", default: 0 },
        dy: { type: "number", default: 0 },
      },
    },
  },
  {
    name: "peekaboo_set_value",
    description: "Set an element value by id or unique label.",
    inputSchema: {
      type: "object",
      properties: { on: { type: "string" }, value: { type: "string" }, snapshot_id: { type: "string" } },
      required: ["on", "value"],
    },
  },
  {
    name: "peekaboo_perform_action",
    description: "Perform an advertised accessibility action on an element.",
    inputSchema: {
      type: "object",
      properties: { on: { type: "string" }, action: { type: "string" }, snapshot_id: { type: "string" } },
      required: ["on", "action"],
    },
  },
  {
    name: "peekaboo_clean",
    description: "Prune stored Peekaboo snapshots.",
    inputSchema: { type: "object", properties: { older_than: { type: "number" } } },
  },
  {
    name: "peekaboo_app",
    description: "Run an app command: list, launch, switch, quit, or relaunch.",
    inputSchema: { type: "object", properties: { command: { type: "string" }, app_id: { type: "string" } }, required: ["command"] },
  },
  {
    name: "peekaboo_window",
    description: "Run a window command: list, focus, close, move, resize, or set-bounds.",
    inputSchema: { type: "object", properties: { command: { type: "string" }, window_id: { type: "string" }, x: { type: "number" }, y: { type: "number" }, width: { type: "number" }, height: { type: "number" }, bounds: { type: "string" } }, required: ["command"] },
  },
  {
    name: "peekaboo_space",
    description: "Run a workspace command: list or switch.",
    inputSchema: { type: "object", properties: { command: { type: "string" }, workspace_id: { type: "string" } }, required: ["command"] },
  },
  {
    name: "peekaboo_menu",
    description: "List menus from the latest snapshot.",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "peekaboo_dialog",
    description: "List dialogs from the latest snapshot.",
    inputSchema: { type: "object", properties: {} },
  },
  { name: "peekaboo_config", description: "Show Peekaboo Linux config.", inputSchema: { type: "object", properties: {} } },
  { name: "peekaboo_run", description: "Run a Peekaboo script file.", inputSchema: { type: "object", properties: { script: { type: "string" } }, required: ["script"] } },
  { name: "peekaboo_agent", description: "Run the capability-aware agent planner.", inputSchema: { type: "object", properties: { goal: { type: "string" } } } },
  { name: "peekaboo_tools", description: "List CLI tools.", inputSchema: { type: "object", properties: {} } },
  { name: "peekaboo_completions", description: "Describe shell completion target.", inputSchema: { type: "object", properties: { shell: { type: "string" } }, required: ["shell"] } },
  { name: "peekaboo_mcp_serve", description: "Report MCP server command.", inputSchema: { type: "object", properties: {} } },
  { name: "peekaboo_gnome_extension", description: "Report optional GNOME extension integration status.", inputSchema: { type: "object", properties: {} } },
  {
    name: "peekaboo_list_apps",
    description: "List visible applications.",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "peekaboo_list_windows",
    description: "List visible windows.",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "peekaboo_permissions",
    description: "Report local automation permissions and backend readiness.",
    inputSchema: { type: "object", properties: {} },
  },
];

export function buildPeekabooCommand(name, args = {}) {
  switch (name) {
    case "peekaboo_screenshot":
      return [...baseCommand, "image", "--mode", "screen", "--path", args.path ?? "-", "--json"];
    case "peekaboo_see":
      return [...baseCommand, "see", "--json"];
    case "peekaboo_click": {
      if (args.x !== undefined || args.y !== undefined) {
        return [...baseCommand, "click", "--x", String(args.x), "--y", String(args.y), "--json"];
      }
      const command = [...baseCommand, "click", "--on", String(args.on), "--json"];
      if (args.snapshot_id) {
        command.splice(command.length - 1, 0, "--snapshot-id", String(args.snapshot_id));
      }
      return command;
    }
    case "peekaboo_type":
      return [...baseCommand, "type", String(args.text ?? ""), "--json"];
    case "peekaboo_hotkey":
      return [...baseCommand, "hotkey", ...(args.keys ?? []).map(String), "--json"];
    case "peekaboo_press":
      return [...baseCommand, "press", ...(args.keys ?? []).map(String), "--json"];
    case "peekaboo_move":
      return [...baseCommand, "move", "--x", String(args.x), "--y", String(args.y), "--json"];
    case "peekaboo_drag":
      return [...baseCommand, "drag", "--from", String(args.from), "--to", String(args.to), "--json"];
    case "peekaboo_swipe":
      return [...baseCommand, "swipe", "--dx", String(args.dx ?? 0), "--dy", String(args.dy ?? 0), "--json"];
    case "peekaboo_scroll":
      return [...baseCommand, "scroll", "--dx", String(args.dx ?? 0), "--dy", String(args.dy ?? 0), "--json"];
    case "peekaboo_set_value": {
      const command = [...baseCommand, "set-value", "--on", String(args.on), "--value", String(args.value), "--json"];
      if (args.snapshot_id) command.splice(command.length - 1, 0, "--snapshot-id", String(args.snapshot_id));
      return command;
    }
    case "peekaboo_perform_action": {
      const command = [...baseCommand, "perform-action", "--on", String(args.on), "--action", String(args.action), "--json"];
      if (args.snapshot_id) command.splice(command.length - 1, 0, "--snapshot-id", String(args.snapshot_id));
      return command;
    }
    case "peekaboo_clean":
      return args.older_than === undefined
        ? [...baseCommand, "clean", "--json"]
        : [...baseCommand, "clean", "--older-than", String(args.older_than), "--json"];
    case "peekaboo_app":
      return args.command === "list"
        ? [...baseCommand, "app", "list", "--json"]
        : [...baseCommand, "app", String(args.command), String(args.app_id), "--json"];
    case "peekaboo_window":
      if (args.command === "list") return [...baseCommand, "window", "list", "--json"];
      if (["focus", "close"].includes(args.command)) return [...baseCommand, "window", String(args.command), String(args.window_id), "--json"];
      if (args.command === "move") return [...baseCommand, "window", "move", String(args.window_id), "--x", String(args.x), "--y", String(args.y), "--json"];
      if (args.command === "resize") return [...baseCommand, "window", "resize", String(args.window_id), "--width", String(args.width), "--height", String(args.height), "--json"];
      return [...baseCommand, "window", "set-bounds", String(args.window_id), "--bounds", String(args.bounds), "--json"];
    case "peekaboo_space":
      return args.command === "list"
        ? [...baseCommand, "space", "list", "--json"]
        : [...baseCommand, "space", "switch", String(args.workspace_id), "--json"];
    case "peekaboo_menu":
      return [...baseCommand, "menu", "list", "--json"];
    case "peekaboo_dialog":
      return [...baseCommand, "dialog", "list", "--json"];
    case "peekaboo_config":
      return [...baseCommand, "config", "show", "--json"];
    case "peekaboo_run":
      return [...baseCommand, "run", String(args.script), "--json"];
    case "peekaboo_agent":
      return [...baseCommand, "agent", "--goal", String(args.goal ?? ""), "--json"];
    case "peekaboo_tools":
      return [...baseCommand, "tools", "--json"];
    case "peekaboo_completions":
      return [...baseCommand, "completions", String(args.shell), "--json"];
    case "peekaboo_mcp_serve":
      return [...baseCommand, "mcp", "serve", "--json"];
    case "peekaboo_gnome_extension":
      return [...baseCommand, "gnome-extension", "status", "--json"];
    case "peekaboo_list_apps":
      return [...baseCommand, "list", "apps", "--json"];
    case "peekaboo_list_windows":
      return [...baseCommand, "list", "windows", "--json"];
    case "peekaboo_permissions":
      return [...baseCommand, "permissions", "status", "--json"];
    default:
      throw new Error(`Unknown Peekaboo tool: ${name}`);
  }
}

function discoverWaylandDisplay(runtimeDir, io) {
  try {
    return io
      .readdirSync(runtimeDir)
      .filter((entry) => entry.startsWith("wayland-") && !entry.endsWith(".lock"))
      .find((entry) => io.statSync(`${runtimeDir}/${entry}`).isSocket());
  } catch {
    return undefined;
  }
}

export function buildPeekabooEnv(baseEnv = process.env, io = fs) {
  const env = { ...baseEnv };
  const uid = typeof io.uid === "number" ? io.uid : typeof process.getuid === "function" ? process.getuid() : undefined;
  const runtimeDir = env.XDG_RUNTIME_DIR ?? (uid !== undefined ? `/run/user/${uid}` : undefined);

  if (runtimeDir && io.existsSync(runtimeDir)) {
    env.XDG_RUNTIME_DIR ??= runtimeDir;
    env.DBUS_SESSION_BUS_ADDRESS ??= `unix:path=${runtimeDir}/bus`;
    env.WAYLAND_DISPLAY ??= discoverWaylandDisplay(runtimeDir, io);
  }

  if (env.WAYLAND_DISPLAY && !env.XDG_CURRENT_DESKTOP && !env.XDG_SESSION_DESKTOP) {
    env.XDG_CURRENT_DESKTOP = "COSMIC";
    env.XDG_SESSION_DESKTOP = "COSMIC";
  }

  return env;
}

export function runPeekabooTool(name, args = {}) {
  const [command, ...commandArgs] = buildPeekabooCommand(name, args);
  return new Promise((resolve, reject) => {
    const child = spawn(command, commandArgs, { stdio: ["ignore", "pipe", "pipe"], env: buildPeekabooEnv() });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (chunk) => {
      stdout += chunk;
    });
    child.stderr.on("data", (chunk) => {
      stderr += chunk;
    });
    child.on("error", reject);
    child.on("close", (code, signal) => {
      if (code === 0) {
        resolve(stdout.trim());
      } else {
        reject(new Error(stderr.trim() || `peekaboo exited with ${signal ? `signal ${signal}` : `code ${code}`}`));
      }
    });
  });
}
