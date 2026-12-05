import json
import os
import subprocess
import sys
import unittest

import ai_player
import game_state

SEED = 12345

# Plays (or replays) a seeded game in a fresh interpreter and prints a
# fingerprint of the final state as JSON.
SCRIPT = """
import json, sys
import ai_player, game_state
seed = int(sys.argv[1])
if len(sys.argv) > 2:
  game = game_state.GameState.replay(seed, json.load(open(sys.argv[2])))
else:
  game = ai_player.play_game(seed)
print(json.dumps({"time": game.time_spent, "level": game.character.level,
                  "gold": game.character.gold, "state": game.state,
                  "character": str(game.character), "history": game.history}))
"""

def run_fresh(hash_seed, *args):
    """Run SCRIPT in a new process, with its own string hash seed."""
    env = dict(os.environ, PYTHONHASHSEED=str(hash_seed))
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = subprocess.run([sys.executable, "-c", SCRIPT] + [str(a) for a in args],
                         cwd=root, env=env, capture_output=True, text=True,
                         check=True).stdout
    return json.loads(out)

class TestDeterminism(unittest.TestCase):

    def test_same_seed_same_game_across_processes(self):
        # Hash seeds differ, so any iteration over sets of strings or of
        # objects hashed by id would make these games diverge.
        first = run_fresh(1, SEED)
        second = run_fresh(2, SEED)
        self.assertEqual(first, second)
        self.assertEqual(first["state"][-1], "VICTORY")

    def test_replay_reproduces_game(self):
        game = ai_player.play_game(SEED)
        replayed = game_state.GameState.replay(SEED, game.history)
        self.assertEqual(replayed.current_state(), "VICTORY")
        self.assertEqual(replayed.time_spent, game.time_spent)
        self.assertEqual(str(replayed.character), str(game.character))

    def test_replay_in_fresh_process(self):
        game = ai_player.play_game(SEED)
        path = os.path.join(os.environ.get("TMPDIR", "/tmp"),
                            "srs-replay-{}.json".format(os.getpid()))
        with open(path, "w") as f:
            json.dump(game.history, f)
        try:
            result = run_fresh(3, SEED, path)
        finally:
            os.remove(path)
        self.assertEqual(result["time"], game.time_spent)
        self.assertEqual(result["character"], str(game.character))

if __name__ == "__main__":
    unittest.main()
