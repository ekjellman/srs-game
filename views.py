"""
JSON-ready snapshots of the game, for user interfaces.

GameState.view() returns a dict built from plain values (dicts, lists,
strings, numbers, booleans and None), so it can be sent across a
JavaScript boundary or serialized as-is. A UI should be able to draw any
screen from the view, together with the events returned by
GameState.choose, without inspecting game objects directly.

Fields named "icon", "scene", "shop" and "image" hold art keys: stable,
style-independent names that a UI maps to image files (see bin/import-art
and the assets folder).
"""
import re

from character import STAT_ORDER, TRAITS
from equipment import STATS, DEFENSES, SLOTS, RARITY
import skills

# Directions of the four choices, in the order get_choices returns them.
DIRECTIONS = ["up", "left", "right", "down"]

# The backdrop for each location, by game state. Other states (combat,
# menus, shops) are drawn over the backdrop of the location beneath them.
SCENES = {"CHAR_CREATE": "town", "TOWN": "town", "OUTSIDE": "outside",
          "ACCEPT_QUEST": "outside", "QUEST": "quest", "TOWER": "tower",
          "DUNGEON": "dungeon", "SUMMIT": "summit", "STRONGHOLD": "stronghold",
          "RUNE_WORLD": "rune-world", "VICTORY": "summit"}

def slug(name):
  """Art key for a name, e.g. "Combobreaker!" -> "combobreaker"."""
  return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

def class_slug(obj):
  """Art key for an object's class, e.g. HPStone -> "hp-stone"."""
  name = type(obj).__name__
  name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1-\2", name)
  name = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", name)
  return name.lower()

def equipment_icon(item):
  """Art key for equipment, e.g. "weapon-magic-3" or "hat-0"."""
  if SLOTS[item.slot] == "Weapon":
    kind = "magic" if item.attributes.get("Type") == "Magic" else "physical"
    return "weapon-{}-{}".format(kind, item.rarity)
  return "{}-{}".format(SLOTS[item.slot].lower(), item.rarity)

def scene(game):
  """Art key for the backdrop of the current location."""
  for state in reversed(game.state):
    if state in SCENES:
      key = SCENES[state]
      if key == "dungeon" and game.infinity_dungeon:
        key = "infinity-dungeon"
      return key
  return "town"

def effect_view(effect, kind):
  return {"name": effect.get_name(),
          "icon": slug(effect.get_name()),
          "kind": kind,  # "buff" or "debuff"
          # NB: Some effects (e.g. Substitute) never expire.
          "duration": getattr(effect, "duration", None),
          "quantity": effect.quantity,
          "text": str(effect)}

def effects_view(buffs, debuffs):
  return ([effect_view(b, "buff") for b in buffs] +
          [effect_view(d, "debuff") for d in debuffs])

def equipment_view(item):
  if item is None:
    return None
  attributes = item.attributes
  stats = []
  for stat in STATS + DEFENSES:  # __:opov
    if stat in attributes:
      stats.append({"name": stat, "value": attributes[stat]})
  result = {"slot": item.slot,
            "slot_name": SLOTS[item.slot],
            "level": item.item_level,
            "rarity": item.rarity,
            "rarity_name": RARITY[item.rarity],
            "icon": equipment_icon(item),
            "enchant_count": item.enchant_count,
            "reforge_count": item.reforge_count,
            "stats": stats,
            "text": str(item)}
  if SLOTS[item.slot] == "Weapon":
    result["weapon"] = {"damage_type": attributes.get("Type"),
                        "low": attributes.get("Low", 0),
                        "high": attributes.get("High", 0)}
  return result

def comparison_view(current, new):
  """Stat-by-stat difference between equipped and offered equipment."""
  differences = []
  for stat in STATS + DEFENSES:  # __:opov
    delta = new.attributes.get(stat, 0) - current.attributes.get(stat, 0)
    if delta != 0:
      differences.append({"name": stat, "delta": delta})
  result = {"current": equipment_view(current),
            "new": equipment_view(new),
            "differences": differences}
  if SLOTS[current.slot] == "Weapon":
    def average(item):
      return (item.attributes.get("Low", 0) + item.attributes.get("High", 0)) / 2.0
    result["average_damage_delta"] = average(new) - average(current)
    result["damage_type_change"] = (current.attributes.get("Type") !=
                                    new.attributes.get("Type"))
  return result

def skill_view(skill):
  return {"name": skill.get_name(),
          "icon": slug(skill.get_name()),
          "level": skill.level,
          "sp_cost": skill.sp_cost(),
          "once_per_battle": skill.once_per_battle(),
          "description": skill.get_description()}

def stats_view(combatant):
  return [{"name": stat,
           "base": combatant.stats[stat],
           "effective": combatant.get_effective_stat(stat)}
          for stat in STAT_ORDER]

def character_view(character):
  return {"name": character.name,
          "specialization": character.specialization,
          "level": character.level,
          "exp": character.exp,
          "next_level_exp": character.next_level_exp(),
          "hp": int(character.current_hp),
          "max_hp": character.max_hp,
          "sp": int(character.current_sp),
          "max_sp": character.max_sp,
          "gold": character.gold,
          "line_of_credit": character.line_of_credit(),
          "runes": character.runes,
          "stats": stats_view(character),
          "equipment": [equipment_view(e) for e in character.equipment],
          "materials": [{"rarity": i, "rarity_name": RARITY[i],
                         "count": character.materials[i]}
                        for i in range(len(character.materials))],
          "traits": [{"name": trait, "icon": slug(trait),
                      "level": character.traits[trait],
                      "description": TRAITS[trait]}
                     for trait in TRAITS if character.traits.get(trait, 0) > 0],
          "skills": [skill_view(s) for s in character.skills],
          "effects": effects_view(character.buffs, character.debuffs),
          "items": [item_view(item) for item in character.items]}

def monster_view(monster, libra_level):
  """What the player can see of a monster; more with the Libra trait."""
  result = {"name": monster.name,
            "level": monster.level,
            "elite": monster.boss,
            "type": monster.monster_type,
            "image": monster.image,  # A sprite key; see monster.sprite_keys.
            "hp_percent": int(100 * monster.current_hp // monster.max_hp),
            "effects": effects_view(monster.buffs, monster.debuffs)}
  if libra_level > 0:
    result["hp"] = monster.current_hp
    result["max_hp"] = monster.max_hp
    result["stats"] = stats_view(monster)
  return result

def quest_view(quest):
  if quest is None:
    return None
  return {"level": quest.level,
          "remaining_monsters": [m.name for m in quest.monsters],
          "complete": quest.complete(),
          "gold_reward": quest.gp_reward,
          "exp_reward": quest.xp_reward,
          "treasure_reward": quest.treasure_reward}

def icon(category, key):
  return {"category": category, "key": key}

def item_view(item):
  return {"name": item.get_name(), "icon": class_slug(item),
          "description": item.get_description()}

def cost_view(character, gold=0, materials=(), runes=0):
  """A price in gold, materials ((rarity, count) pairs) and runes."""
  affordable = ((gold == 0 or character.can_afford(gold)) and
                character.runes >= runes and
                all(character.materials[r] >= n for r, n in materials))
  return {"gold": gold,
          "materials": [{"rarity": r, "rarity_name": RARITY[r], "count": n}
                        for r, n in materials],
          "runes": runes,
          "affordable": affordable}

def offer(choice, title, icon=None, description="", cost=None, equipment=None):
  """Something a shop offers; choice is the label that selects it, if any."""
  return {"choice": choice, "title": title, "icon": icon,
          "description": description, "cost": cost,
          "equipment": equipment_view(equipment)}

def equipment_icon_view(item):
  return icon("equipment", equipment_icon(item))

def shop_offers(game, shop):
  """Return (mode, offers, comparison) for the current shop screen."""
  import rooms
  character = game.character
  equipment = character.equipment
  if isinstance(shop, rooms.Inn):
    if shop.trading:
      offers = []
      for i, trade in enumerate(shop.inventory):
        if trade:
          item, count, rarity = trade
          offers.append(offer("Trade #{}".format(i + 1), item.get_name(),
                              icon("items", class_slug(item)), item.get_description(),
                              cost_view(character, materials=[(rarity, count)])))
      return "trading", offers, None
    return None, [
        offer("Rest", "Rest", icon("effects", "well-rested"),
              "Become Well Rested. Takes 30 time.",
              cost_view(character, shop.get_rest_cost())),
        offer("Buy Food", "Inn-made Bento", icon("items", "inn-food"),
              "Eat it to become Well Fed.", cost_view(character, shop.get_food_cost())),
        offer("Mysterious Trader", "Mysterious Trader", None,
              "Trade materials for rare goods."),
    ], None
  if isinstance(shop, rooms.Temple):
    return None, [
        offer("Offering", "Offering", icon("effects", "lucky"),
              "The gods may make you Lucky.",
              cost_view(character, shop.get_offering_cost())),
        offer("Blessing", "Blessing", icon("effects", "blessed"),
              "Become Blessed.", cost_view(character, shop.get_blessing_cost())),
        offer("Purify Rune", "Purify Rune", icon("items", "corrupted-rune"),
              "Enter the rune world to cleanse a corrupted rune.",
              cost_view(character, runes=1)),
    ], None
  if isinstance(shop, rooms.TeleportChamber):
    return None, [
        offer(name, name, icon("items", "teleport-stone"),
              "Climb {} level{}.".format(i + 1, "s" if i else ""),
              cost_view(character, materials=[shop.teleport_cost(i)]))
        for i, name in enumerate(rooms.TeleportChamber.TELEPORTS)], None
  if isinstance(shop, rooms.Alchemist):
    return None, [
        offer("Choice #{}".format(i + 1), item.get_name(),
              icon("items", class_slug(item)), item.get_description(),
              cost_view(character, shop.get_cost(item)))
        for i, item in enumerate(shop.inventory) if item], None
  if isinstance(shop, rooms.EquipmentShop):
    if shop.buying:
      item = shop.inventory[shop.shop_choice]
      return "buying", [
          offer("Buy", "Buy", equipment_icon_view(item), "",
                cost_view(character, shop.get_cost(item)), item)
      ], comparison_view(equipment[item.slot], item)
    return None, [
        offer("{} #{}".format(shop.shop_type, i + 1), "{} {}".format(
                  RARITY[item.rarity], SLOTS[item.slot]),
              equipment_icon_view(item), "",
              cost_view(character, shop.get_cost(item)), item)
        for i, item in enumerate(shop.inventory) if item], None
  if isinstance(shop, rooms.Crafthall):
    if shop.crafting:
      item = shop.crafted_piece
      return "crafting", [], comparison_view(equipment[item.slot], item)
    offers = []
    for rarity in (1, 2, 3):
      gold, materials = shop.craft_cost(rarity)
      offers.append(offer("Craft {}".format(RARITY[rarity]),
                          "Craft {}".format(RARITY[rarity]),
                          icon("misc", "material"),
                          "Random {} or better equipment.".format(RARITY[rarity]),
                          cost_view(character, gold, materials)))
    return None, offers, None
  if isinstance(shop, rooms.Enchanter):
    def enchant(name, slot):
      item = equipment[slot]
      return offer("Enchant {}".format(name), "Enchant {}".format(name),
                   equipment_icon_view(item), "Add enchantment #{}.".format(
                       item.enchant_count + 1),
                   cost_view(character, shop.enchant_cost_gold(item),
                             [(item.rarity, shop.enchant_cost_materials(item))]),
                   item)
    if shop.enchanting_armor:
      return "enchant-armor", [enchant("Hat", 1), enchant("Shirt", 2),
                               enchant("Pants", 3)], None
    return None, [enchant("Weapon", 0),
                  offer("Enchant Armor", "Enchant Armor", equipment_icon_view(equipment[2]),
                        "Choose a hat, shirt or pants."),
                  enchant("Accessory", 4)], None
  if isinstance(shop, rooms.Forge):
    def reforge(name, slot):
      item = equipment[slot]
      if not shop.reforgable(item):
        return offer(None, "Reforge {}".format(name), equipment_icon_view(item),
                     "Already level {}; the forge can do no more.".format(item.item_level),
                     None, item)
      return offer("Reforge {}".format(name), "Reforge {}".format(name),
                   equipment_icon_view(item),
                   "Raise it to level {}.".format(shop.level),
                   cost_view(character, shop.reforge_cost_gold(item),
                             [(item.rarity, shop.reforge_cost_materials(item))]),
                   item)
    if shop.forging_armor:
      return "reforge-armor", [reforge("Hat", 1), reforge("Shirt", 2),
                               reforge("Pants", 3)], None
    return None, [reforge("Weapon", 0),
                  offer("Reforge Armor", "Reforge Armor", equipment_icon_view(equipment[2]),
                        "Choose a hat, shirt or pants.")], None
  if isinstance(shop, rooms.TrainingRoom):
    if shop.forgetting:
      return "forget-skill", [
          offer(skill.get_name(), skill.get_name(), icon("skills", slug(skill.get_name())),
                skill.get_description())
          for skill in character.skills], None
    return None, [
        offer("Gain XP", "Train experience", icon("traits", "quick-learner"),
              "Gain {} base EXP.".format(shop.level * 25),
              cost_view(character, shop.xp_training_cost())),
        offer("Gain Stats", "Train stats", icon("traits", "self-improvement"),
              "Gain 1 of a random stat.",
              cost_view(character, shop.stat_training_cost(character))),
        offer("Forget Skill", "Forget a skill", icon("skills", "wither"),
              "Make room to learn another."),
    ], None
  if isinstance(shop, rooms.Dungeon):
    return None, [offer("Enter Dungeon", "Enter the dungeon", None,
                        "A level {} dungeon.".format(shop.level))], None
  return None, [], None

def level_up_skill_view(game):
  options = []
  for choice in game.get_choices():
    if choice in skills.SKILL_NAMES:
      current = game.character.have_skill(choice)
      level = current.level if current else 0
      options.append({"name": choice,
                      "current": skill_view(current) if current else None,
                      "next": skill_view(skills.get_skill(game, choice, level + 1))})
  return {"skills": options}

def screen_view(game):
  """Data specific to the current screen."""
  state = game.current_state()
  character = game.character
  if state == "LOOT_EQUIPMENT":
    current = character.equipment[game.equipment_choice.slot]
    return comparison_view(current, game.equipment_choice)
  if state in ("SHOP", "SHOP_WARNING"):
    shop = game.current_shop
    if getattr(shop, "trading", False):  # The Inn's Mysterious Trader.
      key, name = "mysterious-trader", "Mysterious Trader"
    else:
      key, name = slug(shop.get_name()), shop.get_name()
    mode, offers, comparison = shop_offers(game, shop)
    result = {"shop": key,
              "name": name,
              "level": shop.level,
              "mode": mode,
              "offers": offers}
    if comparison:
      result.update(comparison)
    return result
  if state in ("QUEST", "ACCEPT_QUEST"):
    return {"quest": quest_view(game.quest)}
  if state == "TOWER":
    return {"encounters": game.ascension_encounters}
  if state == "RUNE_WORLD":
    return {"rune_level": game.rune_level + 1}
  if state == "STRONGHOLD":
    return {"room": game.stronghold_room + 1}
  if state == "LEVEL_UP":
    return {"traits": [{"name": t, "icon": slug(t), "description": TRAITS[t],
                        "level": character.traits.get(t, 0)}
                       for t in game.get_choices() if t in TRAITS]}
  if state == "LEVEL_UP_SKILL":
    return level_up_skill_view(game)
  if state == "USE_SKILL":
    options = []
    for skill in character.skills:
      option = skill_view(skill)
      option["affordable"] = skill.sp_cost() <= character.current_sp
      option["used"] = (skill.once_per_battle() and
                        skill.get_name() in game.skills_used)
      options.append(option)
    return {"skills": options}
  if state == "TOWN":
    return {"shops": [{"shop": slug(s.get_name()), "name": s.get_name()}
                      for s in game.towns[game.floor]]}
  if state == "USE_ITEM":
    return {"items": [item_view(item) for item in character.items]}
  if state == "VICTORY":
    return {"time": game.time_spent}
  return {}

def game_view(game):
  choices = game.get_choices()
  monster = None
  if game.monster:
    monster = monster_view(game.monster, game.character.traits.get("Libra", 0))
  return {"state": game.current_state(),
          "scene": scene(game),
          "choices": [{"label": choices[i], "enabled": choices[i] != "",
                       "direction": DIRECTIONS[i]}
                      for i in range(len(choices))],
          "floor": game.floor,
          "frontier": game.frontier,
          "tower": [{"floor": floor,
                     "locked": game.tower_lock[floor],
                     "faction": game.tower_faction[floor],
                     "quest": game.tower_quests[floor] is not None}
                    for floor in range(1, len(game.tower_lock))],
          "infinity_dungeon": game.infinity_dungeon,
          "time": game.time_spent,
          "time_to_refresh": game.time_to_refresh(),
          "tower_update_ready": game.tower_update_ready,
          "character": character_view(game.character),
          "monster": monster,
          "screen": screen_view(game),
          "text": game.panel_text()}

def subclasses(cls):
  """All subclasses of a class, recursively, in a stable order."""
  result = []
  for sub in cls.__subclasses__():
    result.append(sub)
    result.extend(subclasses(sub))
  return sorted(set(result), key=lambda c: c.__name__)

def art_keys():
  """Every art key a view may contain, by category."""
  import effect
  import items
  import rooms
  from game_state import CHOICES
  from monster import sprite_keys
  equipment = []
  for rarity in range(len(RARITY)):
    equipment.append("weapon-physical-{}".format(rarity))
    equipment.append("weapon-magic-{}".format(rarity))
    for slot in SLOTS[1:]:
      equipment.append("{}-{}".format(slot.lower(), rarity))
  # Note: Effect names do not depend on instance state.
  effects = [slug(cls.__new__(cls).get_name())
             for cls in subclasses(effect.Effect)
             if cls not in (effect.Buff, effect.Debuff)]
  shops = [slug(cls.get_name()) for cls in subclasses(rooms.Room)
           if cls is not rooms.EquipmentShop]
  return {"monsters": sprite_keys(),
          "equipment": equipment,
          "items": [class_slug(cls.__new__(cls)) for cls in subclasses(items.Item)],
          "skills": [slug(name) for name in skills.SKILL_NAMES],
          "traits": [slug(name) for name in TRAITS],
          "effects": sorted(set(effects)),
          "shops": shops + ["mysterious-trader"],
          "heroes": [slug(name) for name in CHOICES["CHAR_CREATE"]],
          "scenes": sorted(set(SCENES.values())) + ["infinity-dungeon"]}
