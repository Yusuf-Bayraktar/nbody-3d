import math

import pytest
from pygame import Vector3

from nbody3d.camera import Camera
from nbody3d.physics import Body, Simulation, gravitational_force, random_scene


def test_forces_are_equal_and_opposite():
    a = Body(50, (0, 0, 0), 1)
    b = Body(80, (30, -10, 5), 1)
    assert gravitational_force(a, b) == -gravitational_force(b, a)


def test_force_follows_inverse_square_law():
    a = Body(10, (0, 0, 0), 1)
    near = gravitational_force(a, Body(10, (100, 0, 0), 1)).length()
    far = gravitational_force(a, Body(10, (200, 0, 0), 1)).length()
    assert near / far == pytest.approx(4.0)


def test_total_momentum_is_conserved():
    sim = random_scene(30, seed=1)
    for body in sim.bodies:  # start from a moving system, not only from rest
        body.velocity = Vector3(body.position.y, -body.position.x, 0) * 0.01
    before = sim.total_momentum()
    for _ in range(300):
        sim.step()
    assert (sim.total_momentum() - before).length() < 1e-6 * max(1.0, before.length())


def test_circular_orbit_keeps_energy_and_radius():
    g, big, r = 1000.0, 100_000.0, 300.0
    sim = Simulation(g=g)
    star = sim.add(Body(big, (0, 0, 0), 1))
    planet = sim.add(Body(1, (r, 0, 0), 1))
    v = math.sqrt(g * big / r)
    planet.velocity = Vector3(0, 0, v)
    star.velocity = Vector3(0, 0, -v * planet.mass / star.mass)  # zero total momentum

    start = sim.total_energy()
    period_steps = int(2 * math.pi * r / v / sim.dt)
    for _ in range(2 * period_steps):
        sim.step()

    assert abs(sim.total_energy() - start) / abs(start) < 0.01
    assert planet.position.distance_to(star.position) == pytest.approx(r, rel=0.02)


def test_overlapping_bodies_give_finite_force():
    a = Body(100, (0, 0, 0), 10)
    b = Body(100, (0, 0, 0.001), 10)
    force = gravitational_force(a, b)
    assert all(math.isfinite(c) for c in force)


def test_bodies_at_rest_fall_together():
    sim = Simulation()
    a = sim.add(Body(100, (-50, 0, 0), 1))
    b = sim.add(Body(100, (50, 0, 0), 1))
    for _ in range(10):
        sim.step()
    assert a.position.x > -50 and b.position.x < 50


def test_point_ahead_projects_to_screen_centre():
    cam = Camera()
    x, y, scale = cam.project(Vector3(0, 0, 500), (1000, 800))
    assert (x, y) == pytest.approx((500, 400))
    assert scale == pytest.approx(cam.focal_length / 500)


def test_point_behind_camera_is_not_projected():
    assert Camera().project(Vector3(0, 0, -10), (1000, 800)) is None


def test_camera_right_and_up_match_the_screen():
    cam = Camera(yaw=0.4, pitch=-0.2)
    size = (1000, 800)
    ahead = cam.position + cam.direction * 400
    x, _, _ = cam.project(ahead + cam.right * 50, size)
    _, y, _ = cam.project(ahead + cam.up * 50, size)
    assert x > 500 and y < 400


def test_unproject_inverts_project():
    cam = Camera(position=Vector3(10, -20, 5), yaw=1.1, pitch=0.3)
    size = (1000, 800)
    point = cam.unproject(123, 456, 300, size)
    x, y, _ = cam.project(point, size)
    assert (x, y) == pytest.approx((123, 456))


def test_pitch_is_clamped():
    cam = Camera()
    cam.rotate(0, -100_000)
    assert math.degrees(cam.pitch) == pytest.approx(89.0)


@pytest.mark.parametrize("distance", [5.0, 15.0, 19.0, 25.0, 200.0])
def test_potential_matches_force(distance):
    """-dU/dd must equal the force magnitude, inside and outside contact (s = 20)."""
    from nbody3d.physics import pair_potential

    a = Body(30, (0, 0, 0), 10)
    h = 1e-4

    def u(d):
        return pair_potential(a, Body(70, (d, 0, 0), 10))

    numeric = -(u(distance + h) - u(distance - h)) / (2 * h)
    exact = gravitational_force(Body(70, (distance, 0, 0), 10), a).length()
    assert numeric == pytest.approx(-exact, rel=1e-5)
