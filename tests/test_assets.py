import os
import unittest

from monster import sprite_keys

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

    def test_credits_present(self):
        self.assertTrue(os.path.isfile(os.path.join(ASSETS, "CREDITS.md")))

if __name__ == "__main__":
    unittest.main()
