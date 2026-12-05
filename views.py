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
          "items": [{"name": item.get_name(), "icon": class_slug(item)}
                    for item in character.items]}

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
    return {"shop": key,
            "name": name,
            "level": game.current_shop.level}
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
    return {"items": [{"name": item.get_name(), "icon": class_slug(item)}
                      for item in character.items]}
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
