"""Shot boundaries and the moments that picture and sound must agree on (pure Python)."""
import math

FPS = 30
SUN_ELEVATION = math.radians(11.0)

SHOTS = [  # name, start, end
    ("hero", 0.0, 4.4),
    ("face", 4.4, 7.3),
    ("skim", 7.3, 11.4),
    ("whale", 11.4, 15.8),
    ("gulp", 15.8, 18.9),
    ("hang", 18.9, 21.7),
    ("splash", 21.7, 22.7),
    ("origin", 22.7, 27.0),
]
DURATION = SHOTS[-1][2]

BELLS = [1.05, 4.75, 6.65, 8.55, 9.35, 14.55, 25.75]  # bicycle bell, "brring"
LUNGE_MISS = 6.25   # the pelican snaps at the fish and misses
SKIM_TOUCH = 8.35   # wingtip and front wheel reach the water
SKIM_LEAVE = 10.75
BREACH = 11.85      # whale's nose breaks the surface
WHALE_DOWN = 14.10  # and comes back down
CHOMP = 16.75       # fish caught
GULP = (17.35, 18.45)
STOP = 19.05        # wings stop
DROP = 21.25        # gravity remembers
SPLASH = 22.10
CAPTIONS = [  # start, end, text
    (0.00, 2.20, "everyone asks for a\npelican riding a bicycle"),
    (2.35, 4.40, "nobody asks the bicycle\nwhat it wants"),
    (19.55, 21.55, "no fish.\nno flight."),
    (24.00, 27.00, "and THAT'S\nhow it started"),
]


def shot_at(t):
    for name, a, b in SHOTS:
        if t < b:
            return name, a, b
    return SHOTS[-1]
