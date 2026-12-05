import unittest

from legacy_markup import colorize, log_markup

def span(color, text):
    return '<span style="color: {}">{}</span>'.format(color, text)

class TestLegacyMarkup(unittest.TestCase):

    def test_hp(self):
        self.assertEqual(colorize("Your HP: 80 / 100"),
                         "Your HP: " + span("rgb(0,160,0)", "80 / 100"))
        self.assertEqual(colorize("Your HP: 75 / 100"),
                         "Your HP: " + span("rgb(200,200,0)", "75 / 100"))
        self.assertEqual(colorize("Your HP: 26 / 100"),
                         "Your HP: " + span("rgb(224,136,20)", "26 / 100"))
        self.assertEqual(colorize("Your HP: 25 / 100"),
                         "Your HP: " + span("rgb(255,0,0)", "25 / 100"))

    def test_equipment(self):
        weapon = "(4* E) (Physical 34-40) (4 Def / 5 MDef) +9 Intellect +2 Speed"
        self.assertEqual(colorize("Weapon: " + weapon),
                         "Weapon: " + span("rgb(160,0,160)", weapon))
        hat = "(1 C) (2 Def / 1 MDef) "
        self.assertEqual(colorize("You recycled Hat: " + hat + " for materials."),
                         "You recycled Hat: " + span("rgb(160,160,160)", hat) +
                         " for materials.")

    def test_comparison(self):
        self.assertEqual(colorize("+3 Intellect\n-2 Magic Defense\n+0.5 average damage"),
                         "\n".join([span("rgb(0,160,0)", "+3 Intellect"),
                                    span("rgb(255,0,0)", "-2 Magic Defense"),
                                    span("rgb(0,160,0)", "+0.5 average damage")]))
        # Only whole lines are comparisons.
        self.assertEqual(colorize("Gained +1 Speed."), "Gained +1 Speed.")

    def test_log_markup(self):
        hit = {"type": "damage", "actor": "monster", "text": "Hits for 3 Magic damage."}
        self.assertEqual(log_markup(hit), span("rgb(255,0,0)", hit["text"]))
        hit["actor"] = "character"
        self.assertEqual(log_markup(hit), hit["text"])

if __name__ == "__main__":
    unittest.main()
