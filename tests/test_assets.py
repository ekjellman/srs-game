import os
import unittest

from monster import sprite_keys
from views import art_keys

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "assets")

class TestAssets(unittest.TestCase):

    def test_every_sprite_key_has_art(self):
        styles = os.listdir(os.path.join(ASSETS, "monsters"))
        self.assertGreaterEqual(len(styles), 1)
        for key in sprite_keys():
            if key.startswith("boss"):
                paths = [os.path.join(ASSETS, "bosses", key + ".png")]
            else:
                paths = [os.path.join(ASSETS, "monsters", style, key + ".png")
                         for style in styles]
            for path in paths:
                self.assertTrue(os.path.isfile(path), path)

    def test_every_art_key_has_art(self):
        keys = art_keys()
        paths = []
        for category in ["equipment", "items", "skills", "traits", "effects"]:
            paths += ["icons/{}/{}.png".format(category, k) for k in keys[category]]
        for key in keys["shops"]:
            paths += ["shopfronts/{}.png".format(key),
                      "shopkeepers/dcss/{}.png".format(key)]
        paths += ["heroes/dcss/{}.png".format(k) for k in keys["heroes"]]
        paths += ["scenes/dcss/{}.png".format(k) for k in keys["scenes"]]
        for path in paths:
            self.assertTrue(os.path.isfile(os.path.join(ASSETS, path)), path)

    def test_view_art_keys_are_known(self):
        from game_state import GameState
        keys = art_keys()
        known = set(k for values in keys.values() for k in values)
        game = GameState(7)
        game.choose(game.get_choices()[0])
        view = game.view()
        self.assertIn(view["scene"], keys["scenes"])
        self.assertIn(view["character"]["specialization"].lower(), keys["heroes"])
        for item in view["character"]["equipment"]:
            self.assertIn(item["icon"], keys["equipment"])
        for shop in view["screen"].get("shops", []):
            self.assertIn(shop["shop"], keys["shops"])

    def test_credits_present(self):
        self.assertTrue(os.path.isfile(os.path.join(ASSETS, "CREDITS.md")))

if __name__ == "__main__":
    unittest.main()
