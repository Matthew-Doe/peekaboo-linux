#!/usr/bin/env node
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const root = dirname(fileURLToPath(import.meta.url));
const serverPath = join(root, "mcp", "server.js");

function start() {
  const child = spawn(process.execPath, [serverPath], {
    stdio: "inherit",
  });

  child.on("exit", (code, signal) => {
    if (signal || code !== 0) {
      setTimeout(start, 500);
    }
  });
}

start();
