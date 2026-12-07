# nbody-3d

An interactive 3D n-body gravity simulation written in Python with pygame. Every body attracts every other body through Newton's law of universal gravitation, and the scene is drawn with a perspective projection written from scratch (no OpenGL or 3D engine). You can fly through the scene with a first-person camera and drop new bodies into it with the mouse.

![Demo](docs/demo.gif)

I first built it for a project at Izmit BILSEM (Science and Art Center) in 2024-2025, "Newton Physics Simulations", which aimed to show high school physics topics that cannot be tried in a lab. This repository packages the final version of the n-body part, fixes a few bugs and adds tests.

## Running

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Yusuf-Bayraktar/nbody-3d.git
cd nbody-3d
uv run nbody-3d
```

Without uv:

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
python -m nbody3d
```

Options:

| Option | Default | Meaning |
|---|---|---|
| `--bodies N` | 60 | number of small bodies |
| `--seed N` | random | start from the same layout every time |
| `--substeps N` | 1 | physics steps per frame; more is more accurate and slower |

## Controls

| Input | Action |
|---|---|
| Mouse | look around |
| W / A / S / D | move forward / left / back / right |
| Space / Left Ctrl (or Shift) | move up / down |
| Left click (hold) | add a body in front of the camera; holding longer makes it heavier |
| 1 | trails on/off |
| 2 | shaded sphere sprite on/off |
| 3 | energy and momentum readout on/off |
| P | pause |
| R | reset the scene |
| Esc | release / capture the mouse |
| F11 | fullscreen |

![Screenshot with the energy readout](docs/screenshot.png)

## How it works

**Gravity.** For every pair of bodies the force is

```
F = G * m1 * m2 * (r2 - r1) / d^3,   d = max(|r2 - r1|, R1 + R2)
```

Each pair is computed once and the opposite force goes to the other body (Newton's third law), so the cost is O(n^2) per step. Clamping the distance to the sum of the radii keeps the force finite when two bodies overlap; inside that range the force grows linearly with distance, like inside a uniform sphere.

**Integration.** Semi-implicit (symplectic) Euler at a fixed step of 1/120 s: velocities are updated from the current forces, then positions move with the new velocities. It is cheap and, unlike plain Euler, keeps the energy error bounded instead of letting it grow over time.

**Units.** The simulation uses scene units instead of SI units: distances are about one pixel at the default view and G is set to 1000 so the motion is visible in real time. Masses are 10-100 for the small bodies and 100,000 for the central one. All bodies start at rest and fall towards the common centre of mass.

**Rendering.** Each point is projected with a pinhole camera model: its offset from the camera is split into right, up and forward components, and screen coordinates are `centre + (right, -up) * focal_length / forward`. Bodies are sorted by depth and drawn far to near (painter's algorithm). The camera direction comes from yaw and pitch angles, and pitch is limited to +-89 degrees. The shaded sphere is generated in code with Lambert shading, so the project has no image assets.

**Accuracy.** Total momentum is conserved to floating-point round-off (about 1e-9). With the default step, total energy in the default scene stays within about 10% over 30 seconds (3,600 steps); most of the error comes from close passes near the heavy body. `--substeps 4` brings it to about 2%. Press 3 to watch the drift live.

## Tests

```bash
uv run pytest
```

The tests check Newton's third law, the inverse-square law, momentum conservation, energy and radius on a circular orbit, that the potential energy matches the force (inside and outside contact) and the camera projection.

## Project layout

```
nbody3d/
  physics.py   bodies, forces, time step, energy and momentum
  camera.py    first-person camera, projection and unprojection
  render.py    depth-sorted drawing, trails, sphere sprite, HUD
  app.py       window, input and main loop
  config.py    constants
original/      the 2025 version as it was used in the BILSEM project
tests/
```

## Changes from the 2025 version

The original single file is kept in `original/`. While packaging it I changed:

- Kinetic energy was computed as `0.5 * G * m1 * m2 / d` for each pair instead of `0.5 * m * v^2` for each body, so the energy readout was wrong. Potential energy now also matches the force when bodies overlap.
- The camera turned around the z axis for horizontal mouse movement, so looking left and right did not work from the starting position, and the pitch limit was computed but never applied. The camera now uses yaw and pitch angles.
- Bodies added with the mouse were placed at the camera's own depth, so they were never drawn. They now appear in front of the camera.
- The energy calculation, which costs frame rate, is now switched with the 3 key instead of being commented out.
- The code is split into modules without global state, and pause, reset, `--seed` and `--substeps` were added.

## License

MIT. See [LICENSE](LICENSE).
