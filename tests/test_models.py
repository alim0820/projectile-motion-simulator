"""Unit and invariant tests for atmospheric, aerodynamic, buoyancy, and planetary models."""

import math
import random
import unittest

from src.atmosphere import (
    ISA_EARTH_RADIUS,
    ISA_MAX_GEOMETRIC_ALT_M,
    PLANET_PRESETS,
    SEA_LEVEL_DENSITY,
    SEA_LEVEL_PRESSURE,
    SEA_LEVEL_TEMP,
    isa_atmosphere_state,
)
from src.physics import (
    DragModel,
    SimulationConfig,
    SolverMethod,
    TerminationStatus,
    force_accelerations,
    local_gravity,
    magnus_lift_coeff,
    morrison_sphere_cd,
    potential_energy,
    run_simulation,
    solve_analytical,
    solve_rk45,
)


class TestAtmosphericAndPhysicalModels(unittest.TestCase):
    """Verify ISA 1976 layers, aerodynamic models, buoyancy, planetary gravity, and invariants."""

    def test_isa_1976_reference_layers_and_limits(self) -> None:
        # Sea level
        s0 = isa_atmosphere_state(0.0)
        self.assertTrue(s0.within_isa_domain)
        self.assertAlmostEqual(s0.temperature_k, SEA_LEVEL_TEMP, places=3)
        self.assertAlmostEqual(s0.pressure_pa, SEA_LEVEL_PRESSURE, places=2)
        self.assertAlmostEqual(s0.density_kg_m3, SEA_LEVEL_DENSITY, places=4)
        self.assertAlmostEqual(s0.speed_of_sound_m_s, 340.29, places=1)

        # Check representative geopotential altitudes converted to geometric altitude
        expected = [
            (11_000.0, 216.65, 22_632.06, 0.363918),
            (20_000.0, 216.65, 5_474.89, 0.088035),
            (32_000.0, 228.65, 868.02, 0.013225),
            (47_000.0, 270.65, 110.91, 0.001428),
            (51_000.0, 270.65, 66.94, 0.000862),
            (71_000.0, 214.65, 3.956, 6.421e-5),
            (84_852.0, 186.946, 0.373, 6.958e-6),
        ]
        prev_p = s0.pressure_pa
        prev_rho = s0.density_kg_m3
        for h_gp, t_exp, p_exp, rho_exp in expected:
            z = (ISA_EARTH_RADIUS * h_gp) / (ISA_EARTH_RADIUS - h_gp)
            st = isa_atmosphere_state(z)
            self.assertTrue(st.within_isa_domain)
            self.assertAlmostEqual(st.temperature_k, t_exp, places=2)
            self.assertAlmostEqual(st.pressure_pa, p_exp, delta=max(0.02, 1e-3 * p_exp))
            self.assertAlmostEqual(st.density_kg_m3, rho_exp, delta=max(1e-6, 1e-3 * rho_exp))
            self.assertLess(st.pressure_pa, prev_p)
            self.assertLess(st.density_kg_m3, prev_rho)
            prev_p = st.pressure_pa
            prev_rho = st.density_kg_m3

        # Continuous across layer transition at H = 11 km
        z_11 = (ISA_EARTH_RADIUS * 11_000.0) / (ISA_EARTH_RADIUS - 11_000.0)
        below = isa_atmosphere_state(z_11 - 1e-5)
        above = isa_atmosphere_state(z_11 + 1e-5)
        self.assertAlmostEqual(below.density_kg_m3, above.density_kg_m3, places=8)
        self.assertAlmostEqual(below.pressure_pa, above.pressure_pa, places=3)

        # Above 86 km geometric ceiling -> outside ISA domain, zero continuum density
        s_high = isa_atmosphere_state(ISA_MAX_GEOMETRIC_ALT_M + 100.0)
        self.assertFalse(s_high.within_isa_domain)
        self.assertEqual(s_high.density_kg_m3, 0.0)
        self.assertEqual(s_high.pressure_pa, 0.0)

    def test_morrison_sphere_drag_model_regimes_and_stability(self) -> None:
        # Stokes creeping flow limit at low Re: C_D ~ 24 / Re
        self.assertAlmostEqual(morrison_sphere_cd(0.1), 240.0, delta=1.0)
        # Newton turbulent plateau (~0.4-0.5) around Re = 1e4..1e5
        cd_1e4 = morrison_sphere_cd(1e4)
        self.assertTrue(0.38 < cd_1e4 < 0.52)
        # Drag crisis dip around Re = 4e5
        cd_4e5 = morrison_sphere_cd(4e5)
        self.assertLess(cd_4e5, cd_1e4)
        # Ultra-low Re does not overflow or produce NaN
        cd_tiny = morrison_sphere_cd(1e-12)
        self.assertTrue(math.isfinite(cd_tiny))

        # Full trajectory using Morrison sphere model
        cfg = SimulationConfig(
            speed=45.0,
            angle_deg=40.0,
            mass=0.145,
            diameter=0.074,
            drag_model=DragModel.MORRISON_SPHERE,
            air_resistance=True,
        )
        res = run_simulation(cfg)
        self.assertEqual(res.status, TerminationStatus.IMPACT)
        self.assertLess(res.drag_work, 0.0)
        self.assertAlmostEqual(res.energy_balance_residual, 0.0, places=4)

    def test_drag_zero_and_relative_zero_airflow(self) -> None:
        # Zero drag coeff + no buoyancy + no spin matches vacuum
        cfg_zero_cd = SimulationConfig(
            speed=40.0,
            angle_deg=45.0,
            drag_coeff=0.0,
            air_resistance=True,
            buoyancy=False,
            spin_rpm=0.0,
            solver=SolverMethod.RK45,
        )
        exact = solve_analytical(SimulationConfig(speed=40.0, angle_deg=45.0, air_resistance=False))
        res = run_simulation(cfg_zero_cd)
        self.assertAlmostEqual(res.range_x, exact.range_x, places=5)

        # Zero relative airflow (vx == wind_x, vy == wind_y) yields zero drag and zero Magnus
        cfg_match_wind = SimulationConfig(
            speed=20.0, angle_deg=0.0, launch_height=10.0, wind_x=20.0, wind_y=0.0, spin_rpm=3000.0
        )
        _, _, ax_d, ay_d, _, _, ax_m, ay_m = force_accelerations(10.0, 20.0, 0.0, cfg_match_wind)
        self.assertEqual(ax_d, 0.0)
        self.assertEqual(ay_d, 0.0)
        self.assertEqual(ax_m, 0.0)
        self.assertEqual(ay_m, 0.0)

    def test_magnus_lift_directions_and_saturation(self) -> None:
        self.assertEqual(magnus_lift_coeff(0.0), 0.0)
        self.assertLess(magnus_lift_coeff(0.1), magnus_lift_coeff(1.0))
        self.assertLess(magnus_lift_coeff(100.0), 0.5)

        cfg_back = SimulationConfig(speed=30.0, angle_deg=0.0, launch_height=10.0, spin_rpm=2000.0, buoyancy=False)
        cfg_top = SimulationConfig(speed=30.0, angle_deg=0.0, launch_height=10.0, spin_rpm=-2000.0, buoyancy=False)
        _, _, _, _, _, _, ax_mb, ay_mb = force_accelerations(10.0, 30.0, 0.0, cfg_back)
        _, _, _, _, _, _, ax_mt, ay_mt = force_accelerations(10.0, 30.0, 0.0, cfg_top)
        self.assertEqual(ax_mb, 0.0)
        self.assertGreater(ay_mb, 0.0)
        self.assertEqual(ax_mt, 0.0)
        self.assertLess(ay_mt, 0.0)
        self.assertAlmostEqual(ay_mb, -ay_mt, places=9)

    def test_buoyancy_scales_with_density_and_volume(self) -> None:
        cfg_low = SimulationConfig(air_resistance=True, isa_atmosphere=True, buoyancy=True, mass=0.01, diameter=0.1)
        _, ay_g0, _, _, _, ay_b0, _, _ = force_accelerations(0.0, 0.0, 0.0, cfg_low)
        _, ay_g10k, _, _, _, ay_b10k, _, _ = force_accelerations(10_000.0, 0.0, 0.0, cfg_low)
        self.assertGreater(ay_b0, 0.0)
        self.assertLess(ay_b10k, ay_b0)
        self.assertLess(ay_g0, 0.0)
        self.assertEqual(ay_g0, ay_g10k)  # altitude_gravity is False here

    def test_planetary_presets_and_potential_energy(self) -> None:
        moon = PLANET_PRESETS["Moon (1.62000 m/s²)"]
        cfg_moon = SimulationConfig(
            speed=100.0,
            angle_deg=45.0,
            gravity=moon.gravity,
            planet_radius=moon.radius,
            altitude_gravity=True,
            air_resistance=False,
        )
        # g(y) at Moon radius height equals g0 / 4
        self.assertAlmostEqual(local_gravity(moon.radius, cfg_moon), moon.gravity / 4.0, places=9)
        res = run_simulation(cfg_moon)
        self.assertAlmostEqual(res.energy_balance_residual, 0.0, places=5)
        self.assertGreater(potential_energy(1000.0, cfg_moon), 0.0)

    def test_randomized_physical_invariants(self) -> None:
        """Property-style invariant check across deterministic pseudo-random configurations."""
        rng = random.Random(20261207)
        for _ in range(40):
            speed = rng.uniform(5.0, 250.0)
            y0 = rng.uniform(0.0, 100.0)
            min_ang = 5.0 if y0 == 0.0 else -60.0
            angle = rng.uniform(min_ang, 85.0)
            mass = rng.uniform(0.02, 50.0)
            diam = rng.uniform(0.02, 0.30)
            cd = rng.uniform(0.05, 1.2)
            wx = rng.uniform(-15.0, 15.0)
            wy = rng.uniform(-2.0, 2.0)
            spin = rng.uniform(-3000.0, 3000.0)
            alt_g = rng.choice([False, True])
            buoy = rng.choice([False, True])
            drag_model = rng.choice([DragModel.CONSTANT, DragModel.MORRISON_SPHERE])

            cfg = SimulationConfig(
                speed=speed,
                angle_deg=angle,
                launch_height=y0,
                mass=mass,
                diameter=diam,
                drag_coeff=cd,
                drag_model=drag_model,
                wind_x=wx,
                wind_y=wy,
                spin_rpm=spin,
                air_resistance=True,
                isa_atmosphere=True,
                altitude_gravity=alt_g,
                buoyancy=buoy,
                solver=SolverMethod.RK45,
            )
            res = run_simulation(cfg)
            self.assertEqual(res.status, TerminationStatus.IMPACT)
            self.assertGreater(res.flight_time, 0.0)
            self.assertGreaterEqual(res.max_height, y0 - 1e-9)
            self.assertTrue(all(res.times[i] < res.times[i + 1] for i in range(len(res.times) - 1)))
            self.assertTrue(all(math.isfinite(val) for val in (res.range_x, res.max_height, res.impact_speed, res.drag_work)))
            # Work-energy theorem invariant
            scale = max(1.0, abs(res.initial_mechanical_energy))
            self.assertLess(abs(res.energy_balance_residual) / scale, 1e-4)

            # Zero-drag consistency check against analytical solution
            cfg_vac = SimulationConfig(speed=speed, angle_deg=angle, launch_height=y0, air_resistance=False)
            res_vac = solve_analytical(cfg_vac)
            res_num_vac = solve_rk45(SimulationConfig(speed=speed, angle_deg=angle, launch_height=y0, air_resistance=False))
            self.assertAlmostEqual(res_num_vac.range_x, res_vac.range_x, delta=max(1e-4, 1e-5 * abs(res_vac.range_x)))


if __name__ == "__main__":
    unittest.main()
