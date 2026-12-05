// Run the engine in Pyodide, as the browser does, and check it agrees with
// CPython: the same seed and choices must give the same game everywhere.
import { test, before } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { loadPyodide } from "pyodide";
import { ROOT, engineFiles } from "../scripts/engine.mjs";

const SEED = 4242;
// Python that plays a whole game with the AI and prints a fingerprint.
const AI_GAME = `
import ai_player, json
game = ai_player.play_game(${SEED})
fingerprint = json.dumps({"choices": len(game.history), "time": game.time_spent,
                          "view": game.view()}, sort_keys=True)
`;

let pyodide;
before(async () => {
  pyodide = await loadPyodide();
  pyodide.FS.mkdirTree("/engine");
  for (const [name, source] of Object.entries(engineFiles())) {
    pyodide.FS.writeFile(`/engine/${name}`, source);
  }
  pyodide.runPython("import sys; sys.path.insert(0, '/engine')");
});

test("an AI game in Pyodide matches CPython", () => {
  pyodide.runPython(AI_GAME);
  const inPyodide = pyodide.globals.get("fingerprint");
  const inCPython = execFileSync(
    "python3", ["-c", AI_GAME + "print(fingerprint)"],
    { cwd: ROOT, encoding: "utf8", maxBuffer: 1 << 26 }).trim();
  assert.equal(inPyodide, inCPython);
});

test("the bridge saves and restores games", () => {
  const bridge = pyodide.pyimport("bridge");
  let state = JSON.parse(bridge.new_game(SEED));
  assert.equal(state.view.state, "CHAR_CREATE");
  for (const index of [2, 0, 0, 0, 3, 3]) {
    state = JSON.parse(bridge.choose(index));
    assert.ok(state.events.length > 0);
  }
  const restored = JSON.parse(
    bridge.load_game(state.seed, JSON.stringify(state.history)));
  assert.deepEqual(restored.view, state.view);
  assert.deepEqual(restored.history, state.history);
});
