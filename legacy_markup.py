"""
Colors for the legacy text-based UIs (game_app.py and srs.py).

HACK: The game logic used to embed <span style="color: ..."> markup in its
text. It now produces plain text plus structured data (see GameState.view
and the events module), which new UIs should use instead. Until the
legacy UIs are replaced, this module recovers their colors by recognizing
patterns in the plain text, producing the same markup as before.
"""
import re

GREEN_HP = "rgb(0,160,0)"
YELLOW_HP = "rgb(200,200,0)"
ORANGE_HP = "rgb(224,136,20)"
RED_HP = "rgb(255,0,0)"

# Indexed by equipment rarity: Common, Uncommon, Rare, Epic, Legendary.
RARITY_COLORS = ["rgb(160,160,160)", "rgb(0,160,0)", "rgb(0,0,160)",
                 "rgb(160,0,160)", "rgb(255,140,0)"]
RARITY_INITIALS = "CUREL"

GAIN_COLOR = "rgb(0,160,0)"
LOSS_COLOR = "rgb(255,0,0)"
MONSTER_DAMAGE_COLOR = "rgb(255,0,0)"

HP_PATTERN = re.compile(r"Your HP: (\d+) / (\d+)")

# Matches the part of an Equipment string after "Slot: ", e.g.
# "(4* U) (Physical 34-40) (4 Def / 5 MDef) +9 Intellect +2 Speed".
EQUIPMENT_PATTERN = re.compile(
    r"\(\d+\**\s([CUREL])\) "         # level, enchantments, rarity
    r"(?:\(\S+ \d+-\d+\) )?"          # weapon damage, if any
    r"\([^()]*\) "                    # defenses
    r"(?:[+-]\d+ [A-Za-z]+"           # first stat bonus, if any
    r"(?: [+-]\d+ [A-Za-z]+)*)?")     # further stat bonuses

COMPARISON_PATTERN = re.compile(
    r"^([+-])(\d+(?:\.\d+)? (?:Strength|Stamina|Speed|Intellect|Defense|"
    r"Magic Defense|average damage))$", re.MULTILINE)

def span(color, text):
  return '<span style="color: {}">{}</span>'.format(color, text)

def hp_color(current, maximum):
  hp_percent = current * 100 // maximum
  if hp_percent > 75:
    return GREEN_HP
  elif hp_percent > 50:
    return YELLOW_HP
  elif hp_percent > 25:
    return ORANGE_HP
  return RED_HP

def colorize(text):
  """Add color markup to plain game text."""
  text = HP_PATTERN.sub(
      lambda m: "Your HP: " + span(hp_color(int(m.group(1)), int(m.group(2))),
                                   "{} / {}".format(m.group(1), m.group(2))),
      text)
  text = EQUIPMENT_PATTERN.sub(
      lambda m: span(RARITY_COLORS[RARITY_INITIALS.index(m.group(1))],
                     m.group(0)),
      text)
  text = COMPARISON_PATTERN.sub(
      lambda m: span(LOSS_COLOR if m.group(1) == "-" else GAIN_COLOR,
                     m.group(1) + m.group(2)),
      text)
  return text

def log_markup(log):
  """Return the colorized text of a log event."""
  text = colorize(log["text"])
  if log["type"] == "damage" and log["actor"] == "monster":
    return span(MONSTER_DAMAGE_COLOR, text)
  return text
