"""Barnes-Hut gravity: O(n log n) approximation with an octree.

A group of bodies that is far away pulls almost like a single body placed at
its centre of mass. The octree splits space into cubes, each cube into eight
smaller ones, and so on. For every body the tree is walked from the root: a cube
of side s at distance d is used as one body if s / d < theta, otherwise its
children are examined.

A node-by-node walk is slow in plain Python, so both steps are done one tree
level at a time with NumPy. Sorting the bodies along a Morton (Z-order) curve
puts the bodies of every cube next to each other, so a node is just a range of
the sorted list and no node objects are needed.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

MAX_DEPTH = 16  # 2^16 cells per axis
LEAF_SIZE = 8  # nodes with this many bodies or fewer are summed directly
CHUNK = 1024  # bodies walked at once, limits memory use


@dataclass
class Level:
    """All non-empty cubes of one tree level."""

    start: np.ndarray  # the node holds the sorted bodies start..end-1
    end: np.ndarray
    mass: np.ndarray
    centre: np.ndarray  # centre of mass
    max_radius: np.ndarray  # radius of the largest body inside
    first_child: np.ndarray  # children are consecutive nodes of the next level
    child_count: np.ndarray


def morton_keys(pos: np.ndarray, origin: np.ndarray, size: float) -> np.ndarray:
    """Interleave the bits of the x, y and z cell numbers of every body."""
    cells = ((pos - origin) / size * 2**MAX_DEPTH).astype(np.int64)
    np.clip(cells, 0, 2**MAX_DEPTH - 1, out=cells)
    keys = np.zeros(len(pos), dtype=np.int64)
    for bit in range(MAX_DEPTH):
        for axis in range(3):
            keys |= ((cells[:, axis] >> bit) & 1) << (3 * bit + axis)
    return keys


def build_levels(keys: np.ndarray, pos: np.ndarray, mass: np.ndarray, radius: np.ndarray) -> list[Level]:
    """Octree levels from the root down. All arguments are in Morton order."""
    n = len(keys)
    moment = pos * mass[:, None]
    starts = []
    for depth in range(MAX_DEPTH + 1):
        cell = keys >> (3 * (MAX_DEPTH - depth))
        start = np.flatnonzero(np.r_[True, cell[1:] != cell[:-1]])
        starts.append(start)
        if np.diff(np.r_[start, n]).max() <= LEAF_SIZE:
            break  # every node is a leaf, no need to go deeper

    levels = []
    for depth, start in enumerate(starts):
        node_mass = np.add.reduceat(mass, start)
        end = np.r_[start[1:], n]
        if depth + 1 < len(starts):
            first_child = np.searchsorted(starts[depth + 1], start)
            child_count = np.diff(np.r_[first_child, len(starts[depth + 1])])
        else:
            first_child = child_count = np.zeros(len(start), dtype=np.int64)
        levels.append(
            Level(
                start=start,
                end=end,
                mass=node_mass,
                centre=np.add.reduceat(moment, start) / node_mass[:, None],
                max_radius=np.maximum.reduceat(radius, start),
                first_child=first_child,
                child_count=child_count,
            )
        )
    return levels


def expand_ranges(first: np.ndarray, count: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """List the members of many ranges.

    Returns (owner, member): for range k the numbers first[k] .. first[k] +
    count[k] - 1 appear in `member`, with k repeated next to them in `owner`.
    """
    owner = np.repeat(np.arange(len(first)), count)
    offset = np.cumsum(count) - count
    return owner, np.arange(len(owner)) - offset[owner] + first[owner]


def accelerations(pos: np.ndarray, mass: np.ndarray, radius: np.ndarray, g: float, theta: float) -> np.ndarray:
    """Approximate version of forces.accelerations; theta = 0 gives the exact sum."""
    n = len(pos)
    if n == 0:
        return np.zeros_like(pos)
    origin = pos.min(axis=0)
    size = float((pos.max(axis=0) - origin).max()) or 1.0
    keys = morton_keys(pos, origin, size)
    order = np.argsort(keys, kind="stable")
    pos, mass, radius = pos[order], mass[order], radius[order]
    levels = build_levels(keys[order], pos, mass, radius)

    acc = np.empty_like(pos)
    for begin in range(0, n, CHUNK):
        bodies = np.arange(begin, min(begin + CHUNK, n))
        acc[bodies] = _walk(bodies, levels, size, pos, mass, radius, theta)
    result = np.empty_like(acc)
    result[order] = acc  # back to the caller's order
    return g * result


def _walk(
    bodies: np.ndarray,
    levels: list[Level],
    size: float,
    pos: np.ndarray,
    mass: np.ndarray,
    radius: np.ndarray,
    theta: float,
) -> np.ndarray:
    acc = np.zeros((len(bodies), 3))

    def pull(body: np.ndarray, offset: np.ndarray, d2: np.ndarray, source_mass: np.ndarray) -> None:
        weight = source_mass / (d2 * np.sqrt(d2))
        for axis in range(3):
            acc[:, axis] += np.bincount(body - bodies[0], weight * offset[:, axis], minlength=len(bodies))

    # (body, node) pairs still to be examined; at first every body and the root
    body = bodies
    node = np.zeros(len(bodies), dtype=np.int64)
    for depth, level in enumerate(levels):
        side = size / 2**depth
        offset = level.centre[node] - pos[body]
        d2 = np.einsum("ij,ij->i", offset, offset)
        contact = radius[body] + level.max_radius[node]
        contains_body = (level.start[node] <= body) & (body < level.end[node])
        far = (side * side < theta * theta * d2) & (d2 > contact * contact) & ~contains_body
        pull(body[far], offset[far], d2[far], level.mass[node[far]])

        body, node = body[~far], node[~far]
        members = level.end[node] - level.start[node]
        leaf = (members <= LEAF_SIZE) | (level.child_count[node] == 0)

        # Near leaves: body by body, with the same contact rule as direct summation
        owner, other = expand_ranges(level.start[node[leaf]], members[leaf])
        near = body[leaf][owner]
        offset = pos[other] - pos[near]
        d2 = np.einsum("ij,ij->i", offset, offset)
        contact = radius[near] + radius[other]
        pull(near, offset, np.maximum(d2, contact * contact), mass[other])

        # Everything else: replace the node by its children
        body, node = body[~leaf], node[~leaf]
        if len(body) == 0:
            break
        owner, child = expand_ranges(level.first_child[node], level.child_count[node])
        body, node = body[owner], child
    return acc
