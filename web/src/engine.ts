// Promise-based client for the engine worker.
import type { Request, Response } from "./worker";
import type { Snapshot } from "./types";

type Body = Request extends infer R ? (R extends Request ? Omit<R, "id"> : never) : never;

export class Engine {
  private worker = new Worker(new URL("worker.js", import.meta.url), { type: "module" });
  private pending = new Map<number, { resolve: (s: Snapshot) => void; reject: (e: Error) => void }>();
  private nextId = 1;

  constructor(onProgress: (message: string) => void) {
    this.worker.onmessage = (message: MessageEvent<Response>) => {
      const response = message.data;
      if ("progress" in response) {
        onProgress(response.progress);
        return;
      }
      const waiting = this.pending.get(response.id);
      this.pending.delete(response.id);
      if (!waiting) return;
      if ("json" in response) waiting.resolve(JSON.parse(response.json));
      else if ("error" in response) waiting.reject(new Error(response.error));
    };
    this.worker.onerror = (error) => onProgress("The game engine failed to start: " + error.message);
  }

  private send(body: Body): Promise<Snapshot> {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.worker.postMessage({ ...body, id });
    });
  }

  newGame(seed: number) { return this.send({ kind: "new", seed }); }
  load(seed: number, history: string[]) { return this.send({ kind: "load", seed, history }); }
  choose(index: number) { return this.send({ kind: "choose", index }); }
}
