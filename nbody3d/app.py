"""Window, input handling and the main loop."""

from __future__ import annotations

import argparse
import time

import pygame

from . import config
from .camera import Camera
from .physics import METHODS, Body, Simulation, random_scene
from .render import Renderer


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="nbody-3d", description="Interactive 3D n-body gravity simulation.")
    parser.add_argument("--bodies", type=int, default=config.DEFAULT_BODIES, help="number of small bodies (default: %(default)s)")
    parser.add_argument("--seed", type=int, default=None, help="random seed for a reproducible start")
    parser.add_argument("--substeps", type=int, default=1, help="physics steps per frame; higher is more accurate and slower (default: %(default)s)")
    parser.add_argument("--method", choices=METHODS, default="auto", help="force calculation; auto uses Barnes-Hut for large scenes (default: %(default)s)")
    parser.add_argument("--theta", type=float, default=config.THETA, help="Barnes-Hut opening angle; smaller is more accurate and slower (default: %(default)s)")
    return parser.parse_args(argv)


class App:
    def __init__(
        self,
        bodies: int,
        seed: int | None,
        substeps: int = 1,
        method: str = "auto",
        theta: float = config.THETA,
    ) -> None:
        pygame.init()
        pygame.display.set_caption("N-Body Simulation")
        self.windowed_size = (config.WIDTH, config.HEIGHT)
        self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        self.fullscreen = False
        self.clock = pygame.time.Clock()
        self.renderer = Renderer()
        self.body_count = bodies
        self.seed = seed
        self.substeps = max(1, substeps)
        self.method = method
        self.theta = theta
        self.sim: Simulation = self.new_scene()
        self.camera = Camera()

        self.show_trails = True
        self.show_sprites = True
        self.show_energy = False
        self.paused = False
        self.reference_energy: float | None = None
        self.hold_started: float | None = None
        self.set_mouse_captured(True)

    # Mouse capture: hidden cursor + grabbed input puts SDL in relative mode,
    # so the view can turn without the cursor hitting the window edge.
    def set_mouse_captured(self, captured: bool) -> None:
        pygame.event.set_grab(captured)
        pygame.mouse.set_visible(not captured)
        pygame.mouse.get_rel()  # drop the movement collected so far

    @property
    def mouse_captured(self) -> bool:
        return pygame.event.get_grab()

    def toggle_fullscreen(self) -> None:
        if self.fullscreen:
            self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        else:
            self.windowed_size = self.screen.get_size()
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.fullscreen = not self.fullscreen
        self.set_mouse_captured(self.mouse_captured)

    def new_scene(self) -> Simulation:
        sim = random_scene(self.body_count, self.seed)
        sim.dt = config.DT / self.substeps
        sim.method = self.method
        sim.theta = self.theta
        return sim

    def reset(self) -> None:
        self.sim = self.new_scene()
        self.camera = Camera()
        self.reference_energy = None

    def spawn_point(self) -> tuple[int, int]:
        if self.mouse_captured:
            w, h = self.screen.get_size()
            return w // 2, h // 2
        return pygame.mouse.get_pos()

    def spawn_body(self, hold: float) -> None:
        hold = min(max(hold, 0.1), config.SPAWN_MAX_HOLD)
        x, y = self.spawn_point()
        position = self.camera.unproject(x, y, config.SPAWN_DISTANCE, self.screen.get_size())
        self.sim.add(Body(hold * 120, position, hold * 8, (255, 255, 255), trail=True))
        self.reference_energy = None

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.VIDEORESIZE and not self.fullscreen:
            self.windowed_size = (event.w, event.h)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.hold_started = time.monotonic()
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.hold_started is not None:
            self.spawn_body(time.monotonic() - self.hold_started)
            self.hold_started = None
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.set_mouse_captured(not self.mouse_captured)
            elif event.key == pygame.K_1:
                self.show_trails = not self.show_trails
            elif event.key == pygame.K_2:
                self.show_sprites = not self.show_sprites
            elif event.key == pygame.K_3:
                self.show_energy = not self.show_energy
                self.reference_energy = None
            elif event.key == pygame.K_p:
                self.paused = not self.paused
            elif event.key == pygame.K_r:
                self.reset()
            elif event.key == pygame.K_F11:
                self.toggle_fullscreen()
        return True

    def handle_input(self) -> None:
        dx, dy = pygame.mouse.get_rel()
        if self.mouse_captured:
            self.camera.rotate(dx, dy)

        keys = pygame.key.get_pressed()
        s = config.MOVE_SPEED
        self.camera.move(
            forward=s * (keys[pygame.K_w] - keys[pygame.K_s]),
            sideways=s * (keys[pygame.K_d] - keys[pygame.K_a]),
            vertical=s * (keys[pygame.K_SPACE] - (keys[pygame.K_LCTRL] or keys[pygame.K_LSHIFT])),
        )

    def hud(self) -> tuple[list[str], list[str]]:
        on_off = {True: "on", False: "off"}
        lines = [
            f"FPS: {self.clock.get_fps():.1f}",
            f"Bodies: {len(self.sim.bodies)}   Forces: {self.sim.active_method}",
            f"[1] Trails: {on_off[self.show_trails]}   [2] Sphere sprite: {on_off[self.show_sprites]}   [3] Energy: {on_off[self.show_energy]}",
            "[P] Pause   [R] Reset   [ESC] Release mouse   [F11] Fullscreen" + ("   PAUSED" if self.paused else ""),
        ]
        if self.show_energy:
            kinetic = self.sim.kinetic_energy()
            potential = self.sim.potential_energy()
            total = kinetic + potential
            if self.reference_energy is None:
                self.reference_energy = total
            drift = (total - self.reference_energy) / abs(self.reference_energy) * 100 if self.reference_energy else 0.0
            momentum = self.sim.total_momentum().length()
            lines += [
                f"Kinetic: {kinetic:.4e}   Potential: {potential:.4e}",
                f"Total: {total:.4e}   Drift: {drift:+.3f}%   |p|: {momentum:.3e}",
            ]
        pos = self.camera.position
        bottom = [
            f"Yaw: {self.camera.yaw:+.2f} rad   Pitch: {self.camera.pitch:+.2f} rad",
            f"Camera x: {pos.x:.0f}  y: {pos.y:.0f}  z: {pos.z:.0f}",
        ]
        return lines, bottom

    def frame(self) -> None:
        self.handle_input()
        if not self.paused:
            self.sim.advance(self.substeps)
        self.screen.fill(config.BACKGROUND_COLOR)
        self.renderer.draw_scene(self.screen, self.sim, self.camera, self.show_trails, self.show_sprites)
        if self.hold_started is not None:
            hold = min(time.monotonic() - self.hold_started, config.SPAWN_MAX_HOLD)
            self.renderer.draw_spawn_preview(self.screen, self.spawn_point(), hold)
        self.renderer.draw_hud(self.screen, *self.hud())
        pygame.display.flip()
        self.clock.tick(config.FPS)

    def run(self) -> None:
        running = True
        while running:
            for event in pygame.event.get():
                running = self.handle_event(event) and running
            if running:
                self.frame()
        pygame.quit()


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    App(args.bodies, args.seed, args.substeps, args.method, args.theta).run()


if __name__ == "__main__":
    main()
