"""Bodies, the simulation loop and the starting scene."""

from __future__ import annotations

import random

import numpy as np
from pygame import Vector3

from . import barnes_hut, collisions, config, forces

METHODS = ("auto", "direct", "barnes-hut")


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


class Simulation:
    """Bodies and their motion.

    method: "direct" sums every pair, "barnes-hut" uses the octree
    approximation, "auto" picks the faster one for the number of bodies.
    """

    def __init__(
        self,
        g: float = config.G,
        dt: float = config.DT,
        method: str = "auto",
        theta: float = config.THETA,
    ) -> None:
        if method not in METHODS:
            raise ValueError(f"unknown method: {method!r}")
        self.g = g
        self.dt = dt
        self.method = method
        self.theta = theta
        self.bodies: list[Body] = []

    def add(self, body: Body) -> Body:
        self.bodies.append(body)
        return body

    @property
    def active_method(self) -> str:
        if self.method != "auto":
            return self.method
        return "barnes-hut" if len(self.bodies) >= config.BARNES_HUT_FROM else "direct"

    def accelerations(self, pos: np.ndarray, mass: np.ndarray, radius: np.ndarray) -> np.ndarray:
        if self.active_method == "barnes-hut":
            return barnes_hut.accelerations(pos, mass, radius, self.g, self.theta)
        return forces.accelerations(pos, mass, radius, self.g)

    def _arrays(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        pos = np.array([tuple(b.position) for b in self.bodies], dtype=float).reshape(-1, 3)
        mass = np.array([b.mass for b in self.bodies], dtype=float)
        radius = np.array([b.radius for b in self.bodies], dtype=float)
        return pos, mass, radius

    def advance(self, steps: int = 1) -> None:
        """Advance by `steps` time steps with semi-implicit (symplectic) Euler.

        Velocities are updated from the forces at the current positions, then
        positions move with the new velocities. The velocity update is split in
        two halves with the collisions in between: stored velocities lag half a
        step behind the positions, and a bounce has to use the velocity at the
        same moment as the position, otherwise every bounce loses energy.
        """
        for body in self.bodies:
            if body.has_trail:
                body.trail.append(body.position.copy())
                if len(body.trail) > config.TRAIL_LENGTH:
                    body.trail.pop(0)

        pos, mass, radius = self._arrays()
        vel = np.array([tuple(b.velocity) for b in self.bodies], dtype=float).reshape(-1, 3)
        for _ in range(steps):
            half_kick = self.accelerations(pos, mass, radius) * (self.dt / 2)
            vel += half_kick
            collisions.resolve(pos, vel, mass, radius)
            vel += half_kick
            pos += vel * self.dt
        for body, p, v in zip(self.bodies, pos.tolist(), vel.tolist()):
            body.position = Vector3(p)
            body.velocity = Vector3(v)

    def step(self) -> None:
        self.advance(1)

    def kinetic_energy(self) -> float:
        return sum(b.kinetic_energy() for b in self.bodies)

    def potential_energy(self) -> float:
        return forces.potential_energy(*self._arrays(), self.g)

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
