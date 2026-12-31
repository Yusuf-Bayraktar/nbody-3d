"""Perfectly elastic collisions between spheres."""

from __future__ import annotations

import numpy as np

from .barnes_hut import expand_ranges


def contact_pairs(pos: np.ndarray, radius: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Indices (i, j) of all overlapping bodies, each pair once.

    Sweep and prune: bodies are sorted by their left edge on the x axis, so a
    body can only touch those whose left edge comes before its own right edge.
    """
    left = pos[:, 0] - radius
    order = np.argsort(left, kind="stable")
    left = left[order]
    right = left + 2.0 * radius[order]
    after = np.arange(1, len(pos) + 1)
    count = np.searchsorted(left, right, side="left") - after
    first, second = expand_ranges(after, np.maximum(count, 0))
    i, j = order[first], order[second]
    offset = pos[j] - pos[i]
    contact = radius[i] + radius[j]
    touching = np.einsum("ij,ij->i", offset, offset) < contact * contact
    return i[touching], j[touching]


def resolve(pos: np.ndarray, vel: np.ndarray, mass: np.ndarray, radius: np.ndarray) -> int:
    """Bounce overlapping bodies that move towards each other; changes `vel`.

    Only the velocity along the line of centres n changes. With the relative
    normal speed u = (v2 - v1) . n, the impulse J = -2 u m1 m2 / (m1 + m2)
    reverses u and keeps both momentum and kinetic energy. Bodies that already
    move apart are left alone, so a pair does not bounce twice. Positions are not
    corrected: moving bodies would change their potential energy.

    Returns the number of bounces.
    """
    bounces = 0
    for i, j in zip(*contact_pairs(pos, radius)):
        normal = pos[j] - pos[i]
        distance = float(np.sqrt(normal @ normal))
        if distance == 0.0:
            continue  # same centre, no direction to bounce in
        normal /= distance
        speed = float((vel[j] - vel[i]) @ normal)
        if speed >= 0.0:
            continue
        impulse = -2.0 * speed * mass[i] * mass[j] / (mass[i] + mass[j])
        vel[i] -= impulse / mass[i] * normal
        vel[j] += impulse / mass[j] * normal
        bounces += 1
    return bounces
