import numpy as np
import pytest
from reference import gravitational_force, pair_potential

from nbody3d import barnes_hut, config, forces
from nbody3d.physics import Body, Simulation, random_scene

G = config.G


def random_bodies(n, seed=0, spread=1000.0):
    rng = np.random.default_rng(seed)
    pos = rng.uniform(-spread, spread, (n, 3))
    mass = rng.uniform(10, 100, n)
    radius = np.full(n, 10.0)
    mass[0], radius[0] = 100_000.0, 50.0
    return pos, mass, radius


def relative_error(approx, exact):
    return np.linalg.norm(approx - exact, axis=1) / np.linalg.norm(exact, axis=1)


@pytest.mark.parametrize("spread", [40.0, 1000.0])  # crowded (many overlaps) and sparse
def test_numpy_sum_matches_the_pair_formula(spread):
    pos, mass, radius = random_bodies(200, seed=3, spread=spread)  # more than one block
    bodies = [Body(m, tuple(p), r) for m, p, r in zip(mass, pos, radius)]
    expected = [
        sum((gravitational_force(a, b) for b in bodies if b is not a), start=a.position * 0) / a.mass for a in bodies
    ]
    acc = forces.accelerations(pos, mass, radius, G)
    np.testing.assert_allclose(acc, np.array([tuple(e) for e in expected]), rtol=1e-9, atol=1e-9)

    energy = sum(pair_potential(a, b) for i, a in enumerate(bodies) for b in bodies[i + 1 :])
    assert forces.potential_energy(pos, mass, radius, G) == pytest.approx(energy, rel=1e-12)


@pytest.mark.parametrize("spread", [60.0, 1000.0])
def test_barnes_hut_with_zero_angle_is_exact(spread):
    pos, mass, radius = random_bodies(300, seed=1, spread=spread)
    exact = forces.accelerations(pos, mass, radius, G)
    np.testing.assert_allclose(barnes_hut.accelerations(pos, mass, radius, G, theta=0.0), exact, rtol=1e-9)


def test_barnes_hut_error_is_small_and_grows_with_the_angle():
    pos, mass, radius = random_bodies(1500, seed=2)
    mass[0] = 50.0  # without a dominant body, so the small ones matter
    exact = forces.accelerations(pos, mass, radius, G)
    errors = [np.median(relative_error(barnes_hut.accelerations(pos, mass, radius, G, t), exact)) for t in (0.3, 0.5, 1.0)]
    assert errors[0] < errors[1] < errors[2]
    assert errors[1] < 0.01


def test_barnes_hut_handles_bodies_at_the_same_point():
    pos = np.zeros((50, 3))
    pos[25:] = 100.0
    mass, radius = np.full(50, 10.0), np.full(50, 1.0)
    exact = forces.accelerations(pos, mass, radius, G)
    np.testing.assert_allclose(barnes_hut.accelerations(pos, mass, radius, G, theta=0.5), exact, rtol=1e-6)


@pytest.mark.parametrize("n", [0, 1, 2])
def test_tiny_systems(n):
    pos, mass, radius = random_bodies(2)
    pos, mass, radius = pos[:n], mass[:n], radius[:n]
    exact = forces.accelerations(pos, mass, radius, G)
    assert exact.shape == (n, 3)
    np.testing.assert_allclose(barnes_hut.accelerations(pos, mass, radius, G, theta=0.5), exact)


def test_auto_method_depends_on_the_number_of_bodies():
    assert random_scene(10, seed=0).active_method == "direct"
    assert random_scene(config.BARNES_HUT_FROM, seed=0).active_method == "barnes-hut"
    with pytest.raises(ValueError):
        Simulation(method="magic")
