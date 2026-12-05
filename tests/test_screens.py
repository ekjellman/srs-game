import json
import re
import unittest

import ai_player
import game_state
from monster import sprite_keys

SEEDS = [12345, 777]

MARKUP = re.compile(r"<[a-z/]")

def replay_events(seed):
    """Replay a seeded AI game, yielding every event it produces."""
    history = ai_player.play_game(seed).history
    game = game_state.GameState(seed)
    for choice in history:
        for event in game.choose(choice):
            yield event

def replay_screens(seed):
    """Replay a seeded AI game, yielding the game state before each choice."""
    history = ai_player.play_game(seed).history
    game = game_state.GameState(seed)
    for choice in history:
        yield game
        game.choose(choice)
    yield game

class TestScreens(unittest.TestCase):

    def test_every_screen_renders(self):
        states = set()
        for seed in SEEDS:
            for game in replay_screens(seed):
                states.add(game.current_state())
                self.assertEqual(len(game.get_choices()), 4)
                self.assertNotRegex(game.panel_text(), MARKUP)
                self.assertNotRegex(str(game.character), MARKUP)
                view = game.view()
                self.assertNotRegex(json.dumps(view), MARKUP)
                # Must survive a round trip through strict JSON.
                self.assertEqual(json.loads(json.dumps(view, allow_nan=False)), view)
                self.assertEqual(view["state"], game.current_state())
                if view["monster"]:
                    self.assertIn(view["monster"]["image"], sprite_keys())
                self.assertEqual([c["label"] for c in view["choices"]],
                                 game.get_choices())
        # Make sure the games exercised the screens we care most about.
        for state in ["CHAR_CREATE", "TOWN", "SHOP", "OUTSIDE", "TOWER",
                      "COMBAT", "USE_SKILL", "LOOT_EQUIPMENT", "LEVEL_UP",
                      "LEVEL_UP_SKILL", "QUEST", "SUMMIT", "VICTORY"]:
            self.assertIn(state, states)

    def test_events_are_structured(self):
        kinds = set()
        for seed in SEEDS:
            for event in replay_events(seed):
                self.assertIsInstance(event, dict)
                self.assertIsInstance(event["type"], str)
                self.assertIsInstance(event["text"], str)
                self.assertNotRegex(event["text"], MARKUP)
                json.dumps(event)
                kinds.add(event["type"])
                if event["type"] == "damage":
                    self.assertIn(event["actor"], ["character", "monster"])
                    self.assertIsInstance(event["amount"], int)
        for kind in ["action", "message", "turn", "attack", "damage",
                     "encounter", "monster_defeated", "gold", "exp",
                     "level_up", "loot", "floor", "victory"]:
            self.assertIn(kind, kinds)

if __name__ == "__main__":
    unittest.main()
