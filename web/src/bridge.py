"""
Glue between the game engine and the browser UI, run inside Pyodide.

Each function returns a JSON string (cheaper to pass out of Pyodide than a
proxy) with the game's seed, choice history, view and the events of the
last action. The seed and history are all a UI needs to save a game.
"""
import json

from game_state import GameState

game = None
seed = None

def result(events):
  return json.dumps({"seed": seed, "history": game.history,
                     "view": game.view(), "events": events})

def new_game(new_seed):
  global game, seed
  seed = new_seed
  game = GameState(seed)
  return result([])

def load_game(saved_seed, history_json):
  global game, seed
  seed = saved_seed
  game = GameState.replay(seed, json.loads(history_json))
  return result([])

def choose(index):
  return result(game.apply_choice(index))
