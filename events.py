"""
Structured events describing what happened during a turn.

Game logic appends events (or plain strings, for simple narration) to the
logs list passed through each action. GameState.apply_choice normalizes the
result so that every entry is a dict with at least these keys:

  type: kind of event, e.g. "message", "damage", "gold"
  text: human-readable description, with no markup

plus any fields specific to that kind of event, which a UI may use for
animations, sounds, colors and the like.
"""

def event(kind, text, data=None):
  """Create an event of the given kind, with optional extra fields."""
  result = {"type": kind, "text": text}
  if data:
    for key in data:
      result[key] = data[key]
  return result

def as_event(log):
  """Return the given log entry as an event, wrapping plain strings."""
  if isinstance(log, dict):
    return log
  return event("message", log)
