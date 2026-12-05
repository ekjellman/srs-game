import time
from game_state import GameState
from legacy_markup import colorize, log_markup

# Which set of monster art to show; see assets/preview.html for the options.
MONSTER_STYLE = "dcss"

def to_html(text):
  return colorize(text).replace("\n", "<br>")

def sprite_path(key):
  """Path of the image for a monster sprite key (see monster.sprite_keys)."""
  if key.startswith("boss"):
    return "assets/bosses/" + key + ".png"
  return "assets/monsters/" + MONSTER_STYLE + "/" + key + ".png"

class Game:
  def __init__(self):
    # grab DOM elements
    self.encounter_panel = document.getElementById('encounterPanel')
    self.buttons = [
        document.getElementById('buttonU'),
        document.getElementById('buttonL'),
        document.getElementById('buttonR'),
        document.getElementById('buttonD')
    ]
    self.char_panel = document.getElementById('charPanel')
    self.log_panel = document.getElementById('logPanel')
    self.status_bar = document.getElementById('statusBar')

    # listen to events
    window.addEventListener('keydown', self.keydown)
    self.buttons[0].onclick = self.button_press_u
    self.buttons[1].onclick = self.button_press_l
    self.buttons[2].onclick = self.button_press_r
    self.buttons[3].onclick = self.button_press_u

    #self.encounter_panel.innerHTML = "<span style='color: brown'>Hello world</span>"
    #self.encounter_panel.innerHTML += nl() + "Weapon &#x1F5E1"
    #self.encounter_panel.innerHTML += nl() + "Helm &#x26D1"
    #self.encounter_panel.innerHTML += nl() + "Chest &#x1f455"
    #self.encounter_panel.innerHTML += nl() + "Legs &#x1f456"
    #self.encounter_panel.innerHTML += nl() + "Accessory &#x1f48d"

    self.game_state = GameState()
    self.update_ui()

  def update_ui(self, character=True):
    # update encounter panel
    view = self.game_state.view()
    html = ""
    if view["monster"]:
      html += "<img class=\"monster\" src=\"" + sprite_path(view["monster"]["image"]) + "\"><br>"
    self.encounter_panel.innerHTML = html + to_html(view["text"])

    # update character panel
    if character:
      self.char_panel.innerHTML = to_html(str(self.game_state.character))
    else:
      self.char_panel.innerHTML = ''

    # update button labels
    labels = self.game_state.get_choices()
    for i in range(len(self.buttons)):
      if i >= len(labels):
        self.buttons[i].innerHTML = '&nbsp;'
        self.buttons[i].enabled = False
      else:
        self.buttons[i].innerHTML = labels[i] if labels[i] != '' else '&nbsp;'
        self.buttons[i].enabled = labels[i] != ''

    # update status bar
    time_spent = self.game_state.time_spent
    time_left = self.game_state.time_to_refresh()
    update_ready = "*" if self.game_state.tower_update_ready else ""
    self.status_bar.innerHTML = \
        "State: " + str(self.game_state.state) + " &nbsp;&nbsp;&nbsp; " + \
        "Energy: " + str(self.game_state.energy) + " &nbsp;&nbsp;&nbsp; " + \
        "GP: " + str(self.game_state.character.gold) + " &nbsp;&nbsp;&nbsp; " + \
        "Time: " + str(time_spent) + " (" + update_ready + str(time_left) + ")"

  def button_press_u(self): self.button_press(0)
  def button_press_l(self): self.button_press(1)
  def button_press_r(self): self.button_press(2)
  def button_press_d(self): self.button_press(3)

  def button_press(self, number):
    if not self.buttons[number].enabled:
      return
    logs = self.game_state.apply_choice(number)
    for log in logs:
      line = time.strftime("%m/%d/%y %H:%M:%S: ", time.localtime()) + log_markup(log)
      self.log_panel.innerHTML += line.replace("\n", "<br>") + "<br>"
      self.log_panel.scrollTop = self.log_panel.scrollHeight
    self.update_ui()

  def keydown(self, event):
    if event.keyCode == 38: # UP
      self.button_press(0)
    elif event.keyCode == 37: # LEFT
      self.button_press(1)
    elif event.keyCode == 39: # RIGHT
      self.button_press(2)
    elif event.keyCode == 40: # DOWN
      self.button_press(3)
        
game = Game()  # Create and run game

