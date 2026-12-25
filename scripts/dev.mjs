import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const frontend = join(root, "frontend");
const vite = join(frontend, "node_modules", "vite", "bin", "vite.js");
const python = join(root, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");

if (!existsSync(vite) || !existsSync(python)) {
  console.error("Installa le dipendenze con uv sync e npm --prefix frontend ci.");
  process.exit(1);
}

const children = [];
let stopping = false;

function stop(code) {
  if (stopping) return;
  stopping = true;
  process.exitCode = code;
  for (const child of children) child.kill();
}

function start(name, command, args, cwd) {
  const child = spawn(command, args, { cwd, stdio: "inherit" });
  children.push(child);

  child.once("error", (error) => {
    console.error(`${name}: ${error.message}`);
    stop(1);
  });

  child.once("exit", (code) => {
    if (stopping) return;
    console.error(`${name} si è arrestato.`);
    stop(code || 1);
  });
}

process.on("SIGINT", () => stop(130));
process.on("SIGTERM", () => stop(143));

start("Backend", python, ["-m", "uvicorn", "backend.app:app", "--host", "127.0.0.1", "--port", "8000", "--no-access-log"], root);
start("Frontend", process.execPath, [vite, "--host", "127.0.0.1", "--port", "5173", "--strictPort"], frontend);

