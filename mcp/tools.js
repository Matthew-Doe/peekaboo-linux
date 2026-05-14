import { spawn } from "node:child_process";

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
      },
      required: ["on"],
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
    case "peekaboo_scroll":
      return [...baseCommand, "scroll", "--dx", String(args.dx ?? 0), "--dy", String(args.dy ?? 0), "--json"];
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

export function runPeekabooTool(name, args = {}) {
  const [command, ...commandArgs] = buildPeekabooCommand(name, args);
  return new Promise((resolve, reject) => {
    const child = spawn(command, commandArgs, { stdio: ["ignore", "pipe", "pipe"] });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (chunk) => {
      stdout += chunk;
    });
    child.stderr.on("data", (chunk) => {
      stderr += chunk;
    });
    child.on("error", reject);
    child.on("close", (code) => {
      if (code === 0) {
        resolve(stdout.trim());
      } else {
        reject(new Error(stderr.trim() || `peekaboo exited with code ${code}`));
      }
    });
  });
}

