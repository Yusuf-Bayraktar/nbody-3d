"""Plain pair-by-pair formulas, used to check the NumPy versions."""

from pygame import Vector3

from nbody3d import config
from nbody3d.physics import Body


def softened_distance(b1: Body, b2: Body) -> float:
    """Distance used in force and energy terms.

    Bodies closer than the sum of their radii are treated as touching, which
    keeps the force finite (a simple form of softening).
    """
    return max(b1.position.distance_to(b2.position), b1.radius + b2.radius)


def gravitational_force(b1: Body, b2: Body, g: float = config.G) -> Vector3:
    """Force on b1 caused by b2."""
    offset = b2.position - b1.position
    return g * b1.mass * b2.mass * offset / softened_distance(b1, b2) ** 3


def pair_potential(b1: Body, b2: Body, g: float = config.G) -> float:
    """Potential energy matching gravitational_force.

    Outside contact it is the usual -G m1 m2 / d. When the bodies overlap
    (d < s = r1 + r2) the force grows linearly with d, like inside a uniform
    sphere, so the matching potential is -G m1 m2 (3 s^2 - d^2) / (2 s^3).
    """
    d = b1.position.distance_to(b2.position)
    s = b1.radius + b2.radius
    gm = g * b1.mass * b2.mass
    if d >= s:
        return -gm / d
    return -gm * (3 * s * s - d * d) / (2 * s**3)
