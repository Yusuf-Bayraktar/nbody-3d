"""Drawing: depth-sorted circles, trails, a shaded sphere sprite and the HUD."""

from __future__ import annotations

import math

import pygame

from . import config
from .camera import Camera
from .physics import Simulation

SPRITE_RESOLUTION = 128


def make_sphere_sprite(size: int = SPRITE_RESOLUTION) -> pygame.Surface:
    """Lambert-shaded sphere generated in code, so no image files are needed."""
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    light = (-0.45, 0.55, 0.70)
    norm = math.sqrt(sum(c * c for c in light))
    lx, ly, lz = (c / norm for c in light)
    r = size / 2
    for py in range(size):
        for px in range(size):
            x = (px + 0.5 - r) / r
            y = (r - py - 0.5) / r
            d2 = x * x + y * y
            if d2 > 1.0:
                continue
            z = math.sqrt(1.0 - d2)
            diffuse = max(0.0, x * lx + y * ly + z * lz)
            shade = 0.35 + 0.65 * diffuse
            warm = 0.04 * max(0.0, -x)  # slight warm tint on the lit side
            color = (
                min(255, int(255 * (shade + warm))),
                min(255, int(250 * shade)),
                min(255, int(245 * shade)),
            )
            edge = min(1.0, (1.0 - math.sqrt(d2)) * r)  # anti-aliased rim
            surface.set_at((px, py), (*color, int(255 * edge)))
    return surface


class Renderer:
    def __init__(self) -> None:
        self.font = pygame.font.Font(None, 18)
        self.sprite = make_sphere_sprite()
        self._sprite_cache: dict[int, pygame.Surface] = {}

    def _scaled_sprite(self, diameter: int) -> pygame.Surface:
        sprite = self._sprite_cache.get(diameter)
        if sprite is None:
            if len(self._sprite_cache) > 512:
                self._sprite_cache.clear()
            sprite = pygame.transform.smoothscale(self.sprite, (diameter, diameter))
            self._sprite_cache[diameter] = sprite
        return sprite

    def draw_scene(
        self,
        surface: pygame.Surface,
        sim: Simulation,
        camera: Camera,
        show_trails: bool,
        show_sprites: bool,
    ) -> None:
        size = surface.get_size()
        max_radius = max(size) // 2
        # Painter's algorithm: far bodies first so near ones cover them.
        for body in sorted(sim.bodies, key=lambda b: camera.depth(b.position), reverse=True):
            if show_trails and body.trail:
                n = len(body.trail)
                for i, old in enumerate(body.trail):
                    p = camera.project(old, size)
                    if p is None:
                        continue
                    x, y, scale = p
                    age = (i + 1) / n  # 1.0 = newest
                    fade = 0.3 + 0.7 * age
                    color = tuple(int(c * fade) for c in body.color)
                    radius = max(body.radius * scale * age, 0.5)
                    pygame.draw.circle(surface, color, (int(x), int(y)), int(radius))

            p = camera.project(body.position, size)
            if p is None:
                continue
            x, y, scale = p
            radius = min(max(body.radius * scale, config.MIN_RADIUS), max_radius)
            if not (-radius <= x <= size[0] + radius and -radius <= y <= size[1] + radius):
                continue
            if body.sprite and show_sprites:
                image = self._scaled_sprite(max(2, int(2 * radius)))
                surface.blit(image, image.get_rect(center=(int(x), int(y))))
            else:
                pygame.draw.circle(surface, body.color, (int(x), int(y)), int(radius))

    def draw_spawn_preview(self, surface: pygame.Surface, pos: tuple[int, int], hold: float) -> None:
        pygame.draw.circle(surface, (255, 255, 255), pos, max(2, int(hold * 8)), 1)

    def draw_hud(self, surface: pygame.Surface, lines: list[str], bottom_lines: list[str]) -> None:
        for i, text in enumerate(lines):
            surface.blit(self.font.render(text, True, config.HUD_COLOR), (5, 5 + 20 * i))
        h = surface.get_height()
        for i, text in enumerate(reversed(bottom_lines)):
            surface.blit(self.font.render(text, True, config.HUD_COLOR), (5, h - 20 * (i + 1)))
