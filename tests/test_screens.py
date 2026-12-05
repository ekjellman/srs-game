import unittest

import ai_player
import game_state

SEEDS = [12345, 777]

def replay_screens(seed):
    """Replay a seeded AI game, yielding the game state before each choice."""
    history = ai_player.play_game(seed).history
    game = game_state.GameState(seed)
    for choice in history:
        yield game
        game.verification_apply_choice(choice)
    yield game

class TestScreens(unittest.TestCase):

    def test_every_screen_renders(self):
        states = set()
        for seed in SEEDS:
            for game in replay_screens(seed):
                states.add(game.current_state())
                self.assertEqual(len(game.get_choices()), 4)
                game.panel_text()
                str(game.character)
        # Make sure the games exercised the screens we care most about.
        for state in ["CHAR_CREATE", "TOWN", "SHOP", "OUTSIDE", "TOWER",
                      "COMBAT", "USE_SKILL", "LOOT_EQUIPMENT", "LEVEL_UP",
                      "LEVEL_UP_SKILL", "QUEST", "SUMMIT", "VICTORY"]:
            self.assertIn(state, states)

if __name__ == "__main__":
    unittest.main()
