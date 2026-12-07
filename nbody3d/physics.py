"""Newtonian gravity for N bodies (direct pairwise summation, O(n^2))."""

from __future__ import annotations

import random

from pygame import Vector3

from . import config


class Body:
    def __init__(
        self,
        mass: float,
        position: tuple[float, float, float] | Vector3,
        radius: float,
        color: tuple[int, int, int] = (200, 200, 200),
        trail: bool = False,
        sprite: bool = False,
    ) -> None:
        self.mass = float(mass)
        self.position = Vector3(position)
        self.velocity = Vector3(0, 0, 0)
        self.radius = float(radius)
        self.color = color
        self.has_trail = trail
        self.sprite = sprite  # drawn with the shaded sphere sprite
        self.trail: list[Vector3] = []

    def kinetic_energy(self) -> float:
        return 0.5 * self.mass * self.velocity.length_squared()

    def momentum(self) -> Vector3:
        return self.mass * self.velocity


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


class Simulation:
    def __init__(self, g: float = config.G, dt: float = config.DT) -> None:
        self.g = g
        self.dt = dt
        self.bodies: list[Body] = []

    def add(self, body: Body) -> Body:
        self.bodies.append(body)
        return body

    def step(self) -> None:
        """Advance one time step with semi-implicit (symplectic) Euler.

        Velocities are updated from the forces at the current positions, then
        positions move with the new velocities. Each pair is computed once and
        the opposite force is applied to the other body (Newton's third law).
        """
        bodies = self.bodies
        dt = self.dt
        for i, b1 in enumerate(bodies):
            for b2 in bodies[i + 1 :]:
                force = gravitational_force(b1, b2, self.g)
                b1.velocity += force / b1.mass * dt
                b2.velocity -= force / b2.mass * dt

        for body in bodies:
            if body.has_trail:
                body.trail.append(body.position.copy())
                if len(body.trail) > config.TRAIL_LENGTH:
                    body.trail.pop(0)
            body.position += body.velocity * dt

    def kinetic_energy(self) -> float:
        return sum(b.kinetic_energy() for b in self.bodies)

    def potential_energy(self) -> float:
        bodies = self.bodies
        return sum(pair_potential(b1, b2, self.g) for i, b1 in enumerate(bodies) for b2 in bodies[i + 1 :])

    def total_energy(self) -> float:
        return self.kinetic_energy() + self.potential_energy()

    def total_momentum(self) -> Vector3:
        total = Vector3(0, 0, 0)
        for body in self.bodies:
            total += body.momentum()
        return total


def random_scene(count: int = config.DEFAULT_BODIES, seed: int | None = None) -> Simulation:
    """Small bodies at rest scattered in front of the camera, plus one heavy body.

    Same layout as the 2025 version: everything starts at rest and falls
    towards the common centre of mass.
    """
    rng = random.Random(seed)
    sim = Simulation()
    half_w, half_h = config.WIDTH // 2, config.HEIGHT // 2
    for _ in range(count):
        color = tuple(rng.randint(10, 25) * 10 for _ in range(3))
        position = (
            rng.randint(-half_w - 700, half_w + 700),
            rng.randint(-half_h - 700, half_h + 700),
            rng.randint(200, 1400),
        )
        sim.add(Body(rng.randint(10, 100), position, 10, color, trail=True))
    sim.add(Body(100_000, (0, 0, 900), 50, (255, 70, 255), sprite=True))
    return sim
