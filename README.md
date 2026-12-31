# nbody-3d

An interactive 3D n-body gravity simulation written in Python with pygame. Every body attracts every other body through Newton's law of universal gravitation, bodies bounce off each other elastically, and the scene is drawn with a perspective projection written from scratch (no OpenGL or 3D engine). You can fly through the scene with a first-person camera and drop new bodies into it with the mouse.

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
| `--method M` | auto | force calculation: `direct`, `barnes-hut` or `auto` (Barnes-Hut from 3,000 bodies) |
| `--theta X` | 0.7 | Barnes-Hut opening angle; smaller is more accurate and slower |

Trails take most of the frame time in large scenes, so turn them off with 1 above a few hundred bodies.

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

The direct method sums every pair with NumPy, in blocks small enough to stay in the CPU cache, so the cost is O(n^2) per step. Clamping the distance to the sum of the radii keeps the force finite when two bodies overlap; inside that range the force grows linearly with distance, like inside a uniform sphere.

**Barnes-Hut.** For large scenes the forces come from an octree. A group of bodies in a cube of side s at distance d is replaced by its centre of mass when s / d < theta, otherwise the cube is split into eight, which lowers the cost to O(n log n). Building and walking the tree node by node is slow in Python, so the bodies are sorted along a Morton (Z-order) curve, which makes every cube a range of the sorted list, and the walk handles one tree level at a time for all bodies together. Time per force calculation and error compared with the direct sum, for the starting scene on one laptop:

| Bodies | Direct | Barnes-Hut (theta 0.7) | Median error |
|---|---|---|---|
| 1,000 | 5 ms | 8 ms | 0.3% |
| 2,000 | 21 ms | 19 ms | 0.5% |
| 4,000 | 91 ms | 43 ms | 0.6% |
| 8,000 | 360 ms | 103 ms | 0.7% |

The approximation does not treat the two bodies of a pair in exactly the same way, so unlike the direct sum it conserves momentum only approximately.

**Collisions.** Bodies are hard spheres and bounce without losing energy. Overlapping pairs are found by sorting the bodies along the x axis (sweep and prune). For each pair that is moving together, the impulse along the line of centres is `J = -2 u m1 m2 / (m1 + m2)`, where u is the relative normal speed; it reverses u and keeps both momentum and kinetic energy.

**Integration.** Semi-implicit (symplectic) Euler at a fixed step of 1/120 s: velocities are updated from the current forces, then positions move with the new velocities. It is cheap and, unlike plain Euler, keeps the energy error bounded instead of letting it grow over time. Collisions are resolved in the middle of the velocity update, when position and velocity belong to the same moment; resolving them after the full step made every bounce lose energy.

**Units.** The simulation uses scene units instead of SI units: distances are about one pixel at the default view and G is set to 1000 so the motion is visible in real time. Masses are 10-100 for the small bodies and 100,000 for the central one. All bodies start at rest and fall towards the common centre of mass.

**Rendering.** Each point is projected with a pinhole camera model: its offset from the camera is split into right, up and forward components, and screen coordinates are `centre + (right, -up) * focal_length / forward`. Bodies are sorted by depth and drawn far to near (painter's algorithm). The camera direction comes from yaw and pitch angles, and pitch is limited to +-89 degrees. The shaded sphere is generated in code with Lambert shading, so the project has no image assets.

**Accuracy.** With the direct method total momentum is conserved to floating-point round-off (about 1e-9). With the default step, the energy readout in the default scene stays within about 9% over 30 seconds (3,600 steps, seeds 0-2). Most of that comes from the readout itself: the stored velocity is half a step behind the position, which matters for fast bodies near the heavy one. With both taken at the same moment the error stays below 1.5%. `--substeps 4` brings the readout to about 1.5% as well. Press 3 to watch the drift live.

## Tests

```bash
uv run pytest
```

The tests check Newton's third law, the inverse-square law, momentum conservation, energy and radius on a circular orbit, that the potential energy matches the force (inside and outside contact), the NumPy sum against the plain pair formula, Barnes-Hut against the direct sum, elastic collisions and the camera projection.

## Project layout

```
nbody3d/
  physics.py     bodies, time step, energy and momentum
  forces.py      direct force sum and potential energy with NumPy
  barnes_hut.py  octree force approximation
  collisions.py  contact search and elastic bounces
  camera.py      first-person camera, projection and unprojection
  render.py      depth-sorted drawing, trails, sphere sprite, HUD
  app.py         window, input and main loop
  config.py      constants
original/        the 2025 version as it was used in the BILSEM project
tests/
```

## Changes from the 2025 version

The original single file is kept in `original/`. While packaging it I changed:

- Kinetic energy was computed as `0.5 * G * m1 * m2 / d` for each pair instead of `0.5 * m * v^2` for each body, so the energy readout was wrong. Potential energy now also matches the force when bodies overlap.
- The camera turned around the z axis for horizontal mouse movement, so looking left and right did not work from the starting position, and the pitch limit was computed but never applied. The camera now uses yaw and pitch angles.
- Bodies added with the mouse were placed at the camera's own depth, so they were never drawn. They now appear in front of the camera.
- The energy calculation, which costs frame rate, is now switched with the 3 key instead of being commented out.
- The code is split into modules without global state, and pause, reset, `--seed` and `--substeps` were added.
- Forces are computed with NumPy or Barnes-Hut instead of a Python loop over pairs, and bodies bounce off each other instead of passing through.

## License

MIT. See [LICENSE](LICENSE).
