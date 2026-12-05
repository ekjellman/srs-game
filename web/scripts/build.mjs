// Bundle the UI and worker, and pack the engine, into web/dist/.
import * as esbuild from "esbuild";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { WEB, engineFiles, pyodideVersion } from "./engine.mjs";

const dist = join(WEB, "dist");
mkdirSync(dist, { recursive: true });

function packEngine() {
  writeFileSync(join(dist, "engine.json"), JSON.stringify(engineFiles()));
}

const options = {
  entryPoints: [join(WEB, "src", "main.ts"), join(WEB, "src", "worker.ts")],
  outdir: dist,
  bundle: true,
  format: "esm",
  target: "es2022",
  sourcemap: true,
  define: {
    PYODIDE_URL: JSON.stringify(
      `https://cdn.jsdelivr.net/pyodide/v${pyodideVersion()}/full/`),
  },
  logLevel: "info",
};

packEngine();
if (process.argv.includes("--watch")) {
  const context = await esbuild.context(options);
  await context.watch();
  console.log("Watching for changes; rerun to repack the Python engine.");
} else {
  await esbuild.build(options);
}
