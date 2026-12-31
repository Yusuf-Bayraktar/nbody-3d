import numpy as np
import pytest

from nbody3d.collisions import contact_pairs, resolve
from nbody3d.physics import Body, Simulation


def kinetic(vel, mass):
    return 0.5 * float(mass @ (vel**2).sum(axis=1))


def test_equal_masses_swap_velocities_head_on():
    pos = np.array([[0.0, 0, 0], [1.5, 0, 0]])
    vel = np.array([[3.0, 0, 0], [-1.0, 0, 0]])
    assert resolve(pos, vel, np.array([5.0, 5.0]), np.array([1.0, 1.0])) == 1
    np.testing.assert_allclose(vel, [[-1, 0, 0], [3, 0, 0]], atol=1e-12)


def test_light_body_bounces_back_from_a_heavy_one():
    pos = np.array([[0.0, 0, 0], [0, 1.5, 0]])
    vel = np.array([[0.0, 0, 0], [0, -4.0, 0]])
    resolve(pos, vel, np.array([1e9, 1.0]), np.array([1.0, 1.0]))
    assert vel[1, 1] == pytest.approx(4.0)


def test_only_the_normal_part_changes_in_a_glancing_hit():
    pos = np.array([[0.0, 0, 0], [1.0, 1.0, 0]])
    vel = np.array([[2.0, 0, 0], [0.0, 0, 0]])
    resolve(pos, vel, np.array([1.0, 1.0]), np.array([1.0, 1.0]))
    np.testing.assert_allclose(vel, [[1, -1, 0], [1, 1, 0]], atol=1e-12)


def test_many_collisions_keep_momentum_and_kinetic_energy():
    rng = np.random.default_rng(4)
    pos, vel = rng.uniform(-60, 60, (150, 3)), rng.normal(0, 30, (150, 3))
    mass, radius = rng.uniform(1, 500, 150), rng.uniform(4, 15, 150)
    momentum, energy = mass @ vel, kinetic(vel, mass)
    assert resolve(pos, vel, mass, radius) > 50
    np.testing.assert_allclose(mass @ vel, momentum, atol=1e-8)
    assert kinetic(vel, mass) == pytest.approx(energy, rel=1e-12)


def test_separating_or_distant_bodies_are_left_alone():
    pos = np.array([[0.0, 0, 0], [1.5, 0, 0], [50.0, 0, 0]])
    vel = np.array([[-1.0, 0, 0], [1.0, 0, 0], [-9.0, 0, 0]])
    before = vel.copy()
    assert resolve(pos, vel, np.ones(3), np.ones(3)) == 0
    np.testing.assert_array_equal(vel, before)


def test_contact_pairs_match_a_full_search():
    rng = np.random.default_rng(5)
    pos, radius = rng.uniform(-100, 100, (300, 3)), rng.uniform(1, 25, 300)
    found = {tuple(sorted(p)) for p in zip(*(a.tolist() for a in contact_pairs(pos, radius)))}
    expected = {
        (i, j)
        for i in range(300)
        for j in range(i + 1, 300)
        if np.linalg.norm(pos[i] - pos[j]) < radius[i] + radius[j]
    }
    assert found == expected and len(expected) > 100


def test_falling_body_bounces_off_instead_of_passing_through():
    sim = Simulation()
    star = sim.add(Body(100_000, (0, 0, 0), 50))
    ball = sim.add(Body(10, (0, 300, 0), 10))
    heights = []
    for _ in range(3600):
        sim.step()
        heights.append(ball.position.y - star.position.y)
    assert min(heights) > 45  # stays near the surface (contact is at 60)
    # No energy is lost: after 30 seconds of bouncing it still reaches its starting height.
    assert max(heights[-600:]) == pytest.approx(300, rel=0.02)
