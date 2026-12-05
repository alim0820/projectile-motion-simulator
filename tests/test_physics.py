"""Unit tests for the realistic 2D projectile motion physics engine."""

import math
import unittest

from src.physics import (
    EARTH_RADIUS,
    SEA_LEVEL_DENSITY,
    STANDARD_GRAVITY,
    SimulationConfig,
    air_density,
    local_gravity,
    run_simulation,
    solve_analytical,
    solve_numerical,
    validate_config,
)


class TestPhysicsEngine(unittest.TestCase):
    """Verify physical laws, numerical accuracy, and edge cases."""

    def test_analytical_vs_numerical_vacuum_agreement(self) -> None:
        cfg = SimulationConfig(
            speed=50.0,
            angle_deg=37.0,
            launch_height=12.0,
            air_resistance=False,
            altitude_gravity=False,
        )
        exact = solve_analytical(cfg)
        rk4 = solve_numerical(cfg)

        self.assertAlmostEqual(rk4.flight_time, exact.flight_time, places=5)
        self.assertAlmostEqual(rk4.range_x, exact.range_x, places=4)
        self.assertAlmostEqual(rk4.max_height, exact.max_height, places=4)
        self.assertAlmostEqual(rk4.impact_speed, exact.impact_speed, places=4)
        self.assertAlmostEqual(rk4.energy_lost, 0.0, places=4)

    def test_vacuum_symmetry_and_energy_conservation(self) -> None:
        cfg = SimulationConfig(
            speed=40.0,
            angle_deg=60.0,
            launch_height=0.0,
            air_resistance=False,
            altitude_gravity=False,
        )
        res = run_simulation(cfg)

        self.assertAlmostEqual(res.time_to_apex, res.flight_time / 2.0, places=6)
        self.assertAlmostEqual(res.impact_speed, cfg.speed, places=6)
        self.assertAlmostEqual(res.impact_angle_deg, -cfg.angle_deg, places=6)
        self.assertAlmostEqual(res.energy_lost, 0.0, places=6)

        apex_state = res.state_at(res.time_to_apex)
        self.assertAlmostEqual(apex_state.y, res.max_height, places=4)
        self.assertAlmostEqual(apex_state.vy, 0.0, places=3)

    def test_45_deg_maximizes_range_in_vacuum(self) -> None:
        ranges = {}
        for angle in (30.0, 45.0, 60.0):
            cfg = SimulationConfig(speed=35.0, angle_deg=angle, air_resistance=False)
            ranges[angle] = run_simulation(cfg).range_x

        self.assertGreater(ranges[45.0], ranges[30.0])
        self.assertGreater(ranges[45.0], ranges[60.0])
        self.assertAlmostEqual(ranges[30.0], ranges[60.0], places=5)

    def test_downward_launch_from_elevated_height(self) -> None:
        cfg = SimulationConfig(
            speed=20.0,
            angle_deg=-30.0,
            launch_height=50.0,
            air_resistance=False,
        )
        res = run_simulation(cfg)
        self.assertGreater(res.flight_time, 0.0)
        self.assertGreater(res.range_x, 0.0)
        self.assertAlmostEqual(res.max_height, 50.0, places=5)

    def test_validation_rejects_invalid_inputs(self) -> None:
        self.assertIsNotNone(validate_config(SimulationConfig(speed=30.0, angle_deg=0.0, launch_height=0.0)))
        self.assertIsNotNone(validate_config(SimulationConfig(speed=30.0, angle_deg=-15.0, launch_height=0.0)))
        self.assertIsNotNone(validate_config(SimulationConfig(speed=-5.0, angle_deg=45.0)))
        self.assertIsNotNone(validate_config(SimulationConfig(mass=0.0, angle_deg=45.0)))
        self.assertIsNotNone(validate_config(SimulationConfig(diameter=-0.1, angle_deg=45.0)))

    def test_aerodynamic_drag_reduces_range_and_dissipates_energy(self) -> None:
        base = dict(speed=50.0, angle_deg=45.0, mass=0.145, diameter=0.074, drag_coeff=0.47)
        vacuum = run_simulation(SimulationConfig(**base, air_resistance=False))
        drag = run_simulation(SimulationConfig(**base, air_resistance=True, buoyancy=False))

        self.assertLess(drag.range_x, vacuum.range_x)
        self.assertLess(drag.max_height, vacuum.max_height)
        self.assertLess(drag.impact_speed, vacuum.impact_speed)
        self.assertGreater(drag.energy_lost, 0.0)

    def test_wind_affects_range(self) -> None:
        base = dict(speed=30.0, angle_deg=45.0, mass=0.2, diameter=0.08, drag_coeff=0.47, air_resistance=True)
        calm = run_simulation(SimulationConfig(**base, wind_x=0.0))
        tailwind = run_simulation(SimulationConfig(**base, wind_x=15.0))
        headwind = run_simulation(SimulationConfig(**base, wind_x=-15.0))

        self.assertGreater(tailwind.range_x, calm.range_x)
        self.assertLess(headwind.range_x, calm.range_x)

    def test_magnus_spin_lift(self) -> None:
        base = dict(speed=40.0, angle_deg=20.0, mass=0.145, diameter=0.074, drag_coeff=0.35, air_resistance=True)
        no_spin = run_simulation(SimulationConfig(**base, spin_rpm=0.0))
        backspin = run_simulation(SimulationConfig(**base, spin_rpm=2500.0))
        topspin = run_simulation(SimulationConfig(**base, spin_rpm=-2500.0))

        self.assertGreater(backspin.max_height, no_spin.max_height)
        self.assertGreater(backspin.range_x, no_spin.range_x)
        self.assertLess(topspin.max_height, no_spin.max_height)

    def test_isa_atmosphere_density_profile(self) -> None:
        cfg = SimulationConfig(air_resistance=True, isa_atmosphere=True)
        rho_0 = air_density(0.0, cfg)
        rho_5k = air_density(5000.0, cfg)
        rho_11k = air_density(11000.0, cfg)
        rho_20k = air_density(20000.0, cfg)

        self.assertAlmostEqual(rho_0, SEA_LEVEL_DENSITY, places=3)
        self.assertGreater(rho_0, rho_5k)
        self.assertGreater(rho_5k, rho_11k)
        self.assertGreater(rho_11k, rho_20k)

    def test_inverse_square_gravity(self) -> None:
        cfg = SimulationConfig(gravity=STANDARD_GRAVITY, altitude_gravity=True)
        self.assertAlmostEqual(local_gravity(0.0, cfg), STANDARD_GRAVITY, places=6)
        self.assertAlmostEqual(local_gravity(EARTH_RADIUS, cfg), STANDARD_GRAVITY / 4.0, places=6)

    def test_state_at_boundaries(self) -> None:
        cfg = SimulationConfig(speed=35.0, angle_deg=40.0, launch_height=5.0, air_resistance=True)
        res = run_simulation(cfg)

        s0 = res.state_at(0.0)
        self.assertAlmostEqual(s0.x, 0.0, places=6)
        self.assertAlmostEqual(s0.y, 5.0, places=6)
        self.assertAlmostEqual(s0.speed, 35.0, places=5)

        s_end = res.state_at(res.flight_time)
        self.assertAlmostEqual(s_end.x, res.range_x, places=4)
        self.assertAlmostEqual(s_end.y, 0.0, places=4)
        self.assertTrue(math.isfinite(s_end.mechanical_energy))


if __name__ == "__main__":
    unittest.main()
