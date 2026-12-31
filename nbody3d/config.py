"""Simulation and display settings.

Units are "scene units", not SI: distances are roughly pixels at the default
camera distance and G is scaled so that the motion is visible in real time.
"""

WIDTH, HEIGHT = 1000, 800
BACKGROUND_COLOR = (0, 0, 0)
HUD_COLOR = (169, 169, 169)

G = 1000.0  # scaled gravitational constant (SI value would be 6.6743e-11)
THETA = 0.7  # Barnes-Hut opening angle: smaller is more accurate and slower
BARNES_HUT_FROM = 3000  # bodies from which "auto" uses Barnes-Hut

FPS = 120.0
DT = 1.0 / FPS

FOCAL_LENGTH = 300.0  # perspective projection focal length
MIN_RADIUS = 3  # smallest on-screen radius in pixels
TRAIL_LENGTH = 20  # stored positions per body

MOUSE_SENSITIVITY = 0.3  # degrees per pixel of mouse movement
MAX_PITCH_DEG = 89.0
MOVE_SPEED = 5.0  # scene units per frame

DEFAULT_BODIES = 60
SPAWN_DISTANCE = 300.0  # distance in front of the camera for new bodies
SPAWN_MAX_HOLD = 2.5  # seconds; longer clicks make heavier bodies
