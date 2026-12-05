// Web Worker that runs the Python game engine in Pyodide, off the UI thread.
declare const PYODIDE_URL: string;

export type Request =
  | { id: number; kind: "new"; seed: number }
  | { id: number; kind: "load"; seed: number; history: string[] }
  | { id: number; kind: "choose"; index: number };

export type Response =
  | { id: number; ok: true; json: string }
  | { id: number; ok: false; error: string }
  | { id: -1; progress: string };

const scope = self as unknown as DedicatedWorkerGlobalScope;

function progress(message: string) {
  scope.postMessage({ id: -1, progress: message } satisfies Response);
}

async function start() {
  progress("Loading Python…");
  // Note: A computed URL keeps esbuild from trying to bundle Pyodide.
  const { loadPyodide } = await import(/* @vite-ignore */ PYODIDE_URL + "pyodide.mjs");
  const [pyodide, files] = await Promise.all([
    loadPyodide({ indexURL: PYODIDE_URL }),
    fetch(new URL("engine.json", import.meta.url)).then((r) => r.json()),
  ]);
  progress("Loading the game…");
  pyodide.FS.mkdirTree("/engine");
  for (const [name, source] of Object.entries(files as Record<string, string>)) {
    pyodide.FS.writeFile(`/engine/${name}`, source);
  }
  pyodide.runPython("import sys; sys.path.insert(0, '/engine')");
  return pyodide.pyimport("bridge");
}

const bridge = start();

scope.onmessage = async (message: MessageEvent<Request>) => {
  const request = message.data;
  try {
    const engine = await bridge;
    let json: string;
    if (request.kind === "new") json = engine.new_game(request.seed);
    else if (request.kind === "load") json = engine.load_game(request.seed, JSON.stringify(request.history));
    else json = engine.choose(request.index);
    scope.postMessage({ id: request.id, ok: true, json } satisfies Response);
  } catch (error) {
    scope.postMessage({ id: request.id, ok: false, error: String(error) } satisfies Response);
  }
};
