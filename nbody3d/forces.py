"""Pairwise gravity with NumPy (direct summation, O(n^2))."""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np

# Rows handled at once. Small blocks keep the temporary arrays in the CPU cache
# and the memory use at O(n) instead of O(n^2).
BLOCK = 128


def _pair_blocks(pos: np.ndarray, radius: np.ndarray) -> Iterator[tuple]:
    """Offsets, squared distances and squared contact distances, block by block."""
    x, y, z = pos.T
    for start in range(0, len(pos), BLOCK):
        rows = slice(start, start + BLOCK)
        dx = x - x[rows, None]
        dy = y - y[rows, None]
        dz = z - z[rows, None]
        contact = radius + radius[rows, None]
        yield rows, dx, dy, dz, dx * dx + dy * dy + dz * dz, contact * contact


def accelerations(pos: np.ndarray, mass: np.ndarray, radius: np.ndarray, g: float) -> np.ndarray:
    """Acceleration of every body caused by all the others.

    a_i = G * sum_j m_j (r_j - r_i) / d^3 with d = max(|r_j - r_i|, R_i + R_j).
    The offset of a body from itself is zero, so the i = j term adds nothing.
    """
    acc = np.empty_like(pos)
    for rows, dx, dy, dz, d2, contact2 in _pair_blocks(pos, radius):
        np.maximum(d2, contact2, out=d2)
        weight = mass / (d2 * np.sqrt(d2))
        acc[rows, 0] = (weight * dx).sum(axis=1)
        acc[rows, 1] = (weight * dy).sum(axis=1)
        acc[rows, 2] = (weight * dz).sum(axis=1)
    return g * acc


def potential_energy(pos: np.ndarray, mass: np.ndarray, radius: np.ndarray, g: float) -> float:
    """Potential energy that matches the force above.

    Outside contact it is the usual -G m1 m2 / d. When two bodies overlap
    (d < s = r1 + r2) the force grows linearly with d, like inside a uniform
    sphere, so the matching potential is -G m1 m2 (3 s^2 - d^2) / (2 s^3).
    """
    total = 0.0
    for rows, _, _, _, d2, contact2 in _pair_blocks(pos, radius):
        outside = 1.0 / np.sqrt(np.maximum(d2, contact2))
        inside = (3.0 * contact2 - d2) / (2.0 * contact2 * np.sqrt(contact2))
        per_mass = np.where(d2 >= contact2, outside, inside)
        first = np.arange(len(pos))[rows]
        per_mass[np.arange(len(first)), first] = 0.0  # a body has no energy with itself
        total += float(mass[rows] @ (per_mass @ mass))
    return -0.5 * g * total  # every pair was counted twice
