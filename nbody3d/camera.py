"""First-person camera and perspective projection, written without a 3D library."""

from __future__ import annotations

import math

from pygame import Vector3

from . import config

WORLD_UP = Vector3(0, 1, 0)


class Camera:
    def __init__(self, position: Vector3 | None = None, yaw: float = 0.0, pitch: float = 0.0) -> None:
        self.position = Vector3(position) if position is not None else Vector3(0, 0, 0)
        self.yaw = yaw  # radians, rotation around the world up axis
        self.pitch = pitch  # radians, positive looks up
        self.focal_length = config.FOCAL_LENGTH

    @property
    def direction(self) -> Vector3:
        cp = math.cos(self.pitch)
        return Vector3(math.sin(self.yaw) * cp, math.sin(self.pitch), math.cos(self.yaw) * cp)

    @property
    def right(self) -> Vector3:
        return self.direction.cross(WORLD_UP).normalize()

    @property
    def up(self) -> Vector3:
        return self.right.cross(self.direction).normalize()

    def rotate(self, dx: float, dy: float) -> None:
        """Turn by a mouse movement of (dx, dy) pixels."""
        step = math.radians(config.MOUSE_SENSITIVITY)
        self.yaw -= dx * step
        limit = math.radians(config.MAX_PITCH_DEG)
        self.pitch = max(-limit, min(limit, self.pitch - dy * step))

    def move(self, forward: float = 0.0, sideways: float = 0.0, vertical: float = 0.0) -> None:
        self.position += self.direction * forward + self.right * sideways + self.up * vertical

    def project(self, point: Vector3, screen_size: tuple[int, int]) -> tuple[float, float, float] | None:
        """Screen x, y and scale factor of a world point, or None if it is behind the camera."""
        rel = point - self.position
        depth = rel.dot(self.direction)
        if depth <= 0:
            return None
        scale = self.focal_length / depth
        w, h = screen_size
        return w / 2 + rel.dot(self.right) * scale, h / 2 - rel.dot(self.up) * scale, scale

    def depth(self, point: Vector3) -> float:
        return (point - self.position).dot(self.direction)

    def unproject(self, x: float, y: float, depth: float, screen_size: tuple[int, int]) -> Vector3:
        """World point at the given depth that appears at screen position (x, y)."""
        w, h = screen_size
        scale = self.focal_length / depth
        return (
            self.position
            + self.direction * depth
            + self.right * ((x - w / 2) / scale)
            + self.up * (-(y - h / 2) / scale)
        )
