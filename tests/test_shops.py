import json
import unittest

import rooms
import views
from equipment import Equipment
from game_state import GameState

# How to put each kind of shop into each of its submenus.
def trading(shop): shop.trading = True
def enchanting_armor(shop): shop.enchanting_armor = True
def forging_armor(shop): shop.forging_armor = True
def forgetting(shop): shop.forgetting = True
def buying(shop): shop.buying, shop.shop_choice = True, 0
def crafting(shop):
  shop.crafting = True
  shop.crafted_piece = Equipment.get_new_gear(shop.game, shop.level, None, None, 2)

# Shop class -> (setup, mode the view should report).
MODES = {rooms.Inn: (trading, "trading"),
         rooms.Enchanter: (enchanting_armor, "enchant-armor"),
         rooms.Forge: (forging_armor, "reforge-armor"),
         rooms.TrainingRoom: (forgetting, "forget-skill"),
         rooms.EquipmentShop: (buying, "buying"),
         rooms.Crafthall: (crafting, "crafting")}

def shop_classes():
  return [cls for cls in views.subclasses(rooms.Room) if cls is not rooms.EquipmentShop]

class TestShops(unittest.TestCase):

  def shop_screen(self, cls, setup=None):
    game = GameState(5)
    game.choose("Speed")
    game.character.skills = []
    shop = cls(game, 3)
    shop.enter_shop(0.9)
    if setup:
      setup(shop)
    game.current_shop = shop
    game.state.append("SHOP")
    view = json.loads(json.dumps(game.view()))
    return game, view["screen"]

  def check(self, game, screen, mode):
    self.assertEqual(screen["mode"], mode)
    labels = game.get_choices()
    for offer in screen["offers"]:
      if offer["choice"] is not None:
        self.assertIn(offer["choice"], labels)
      if offer["icon"]:
        self.assertIn(offer["icon"]["key"],
                      views.art_keys().get(offer["icon"]["category"], [offer["icon"]["key"]]))

  def test_every_shop_and_mode(self):
    for cls in shop_classes():
      game, screen = self.shop_screen(cls)
      self.check(game, screen, None)
      if cls is not rooms.Dungeon and cls is not rooms.TrainingRoom:
        self.assertTrue(screen["offers"], cls)
      for base, (setup, mode) in MODES.items():
        if issubclass(cls, base):
          game, screen = self.shop_screen(cls, setup)
          self.check(game, screen, mode)

  def test_comparison_while_buying(self):
    _, screen = self.shop_screen(rooms.WeaponShop, buying)
    self.assertIn("differences", screen)
    self.assertEqual(screen["offers"][0]["choice"], "Buy")

if __name__ == "__main__":
  unittest.main()
