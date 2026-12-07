WIDTH, HEIGHT = 1000, 800
BACKGROUND_COLOR = (0, 0, 0)

PLANETS_INFO = {
    "SUN": {
        "mass": 1.989e30,
        "radius": 6.9634e8,
        "color": (200, 220, 15),
        "distance": 0
    },
    "EARTH": {
        "mass": 5.972e24,
        "radius": 6.371e6,
        "color": (20, 80, 250),
        "distance": 1.496e11
    },
    "MOON": {
        "mass": 7.347e22,
        "radius": 1.737e6,
        "color": (170, 175, 180),
        "distance": 3.844e8
    }
}

RADIUS_OF_SUN = 6.9634e8  #m
RADIUS_OF_EARTH = 6.371e6  #m

MASS_OF_SUN = 1.989e30  #kg
MASS_OF_EARTH = 5.972e24  #kg

DISTANCE = 1.496e11  #m
DISTANCE_X = 1e11
DISTANCE_Y = 1e11

G = 6.67430e-11  # 1000

FPS = 120.0
DT = 1 / FPS

MAX_ZOOM_RATE = 1e-2
MIN_RADIUS_RATE = 3
