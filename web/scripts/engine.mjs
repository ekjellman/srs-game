// The Python files the browser needs: the engine plus the bridge.
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export const WEB = dirname(dirname(fileURLToPath(import.meta.url)));
export const ROOT = dirname(WEB);

// Legacy UIs, which import wx and Transcrypt-only modules.
const EXCLUDED = new Set(["game_app.py", "srs.py"]);

/** Map of file name to source for every Python file the engine needs. */
export function engineFiles() {
  const files = {};
  for (const name of readdirSync(ROOT).sort()) {
    if (name.endsWith(".py") && !EXCLUDED.has(name)) {
      files[name] = readFileSync(join(ROOT, name), "utf8");
    }
  }
  files["bridge.py"] = readFileSync(join(WEB, "src", "bridge.py"), "utf8");
  return files;
}

export function pyodideVersion() {
  const pkg = join(WEB, "node_modules", "pyodide", "package.json");
  return JSON.parse(readFileSync(pkg, "utf8")).version;
}
