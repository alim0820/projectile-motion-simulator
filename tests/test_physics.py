"""Unit tests for the realistic 2D projectile motion physics engine."""

import math
import unittest

from src.physics import (
    EARTH_RADIUS,
    SEA_LEVEL_DENSITY,
    STANDARD_GRAVITY,
    IntegrationError,
    InvalidConfigError,
    SimulationConfig,
    SolverMethod,
    TerminationStatus,
    air_density,
    local_gravity,
    run_simulation,
    solve_analytical,
    solve_numerical,
    solve_rk45,
    validate_config,
)


class TestPhysicsEngine(unittest.TestCase):
    """Verify physical laws, numerical accuracy, energy conservation, and failure safety."""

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

        self.assertEqual(rk4.status, TerminationStatus.IMPACT)
        self.assertAlmostEqual(rk4.flight_time, exact.flight_time, places=5)
        self.assertAlmostEqual(rk4.range_x, exact.range_x, places=4)
        self.assertAlmostEqual(rk4.max_height, exact.max_height, places=4)
        self.assertAlmostEqual(rk4.impact_speed, exact.impact_speed, places=4)
        self.assertAlmostEqual(rk4.mechanical_energy_change, 0.0, places=5)
        self.assertAlmostEqual(rk4.drag_work, 0.0, places=6)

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
        self.assertAlmostEqual(res.initial_kinetic_energy, res.final_kinetic_energy, places=6)
        self.assertAlmostEqual(res.mechanical_energy_change, 0.0, places=6)
        self.assertAlmostEqual(res.energy_balance_residual, 0.0, places=6)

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

    def test_validation_rejects_invalid_and_non_finite_inputs(self) -> None:
        invalid_configs = [
            SimulationConfig(speed=30.0, angle_deg=0.0, launch_height=0.0),
            SimulationConfig(speed=30.0, angle_deg=-15.0, launch_height=0.0),
            SimulationConfig(speed=-5.0, angle_deg=45.0),
            SimulationConfig(speed=math.nan, angle_deg=45.0),
            SimulationConfig(speed=math.inf, angle_deg=45.0),
            SimulationConfig(angle_deg=95.0, launch_height=10.0),
            SimulationConfig(angle_deg=math.nan, launch_height=10.0),
            SimulationConfig(launch_height=-1.0, angle_deg=45.0),
            SimulationConfig(mass=0.0, angle_deg=45.0),
            SimulationConfig(diameter=-0.1, angle_deg=45.0),
            SimulationConfig(gravity=0.0, angle_deg=45.0),
            SimulationConfig(drag_coeff=-0.01, angle_deg=45.0),
            SimulationConfig(planet_radius=-100.0, angle_deg=45.0),
            SimulationConfig(wind_x=math.inf, angle_deg=45.0),
            SimulationConfig(spin_rpm=math.nan, angle_deg=45.0),
            SimulationConfig(rtol=0.0, angle_deg=45.0),
            SimulationConfig(atol=-1e-9, angle_deg=45.0),
            SimulationConfig(min_step=1.0, max_step=0.1, angle_deg=45.0),
            SimulationConfig(max_steps=0, angle_deg=45.0),
            SimulationConfig(max_sim_time=0.0, angle_deg=45.0),
        ]
        for cfg in invalid_configs:
            self.assertIsNotNone(validate_config(cfg), f"Expected validation failure for {cfg}")
            with self.assertRaises(InvalidConfigError):
                run_simulation(cfg)

    def test_max_steps_reached_fails_explicitly(self) -> None:
        cfg = SimulationConfig(speed=50.0, angle_deg=45.0, air_resistance=True, max_steps=5, fixed_step=0.01)
        with self.assertRaises(IntegrationError) as ctx:
            solve_numerical(cfg)
        self.assertEqual(ctx.exception.status, TerminationStatus.MAX_STEPS_REACHED)

    def test_no_ground_impact_when_updraft_exceeds_terminal_velocity(self) -> None:
        # Light ping-pong ball in a massive 50 m/s updraft will not return to ground
        cfg = SimulationConfig(
            speed=10.0,
            angle_deg=45.0,
            mass=0.0027,
            diameter=0.04,
            drag_coeff=0.47,
            air_resistance=True,
            wind_y=50.0,
            max_sim_time=5.0,
        )
        with self.assertRaises(IntegrationError) as ctx:
            run_simulation(cfg)
        self.assertEqual(ctx.exception.status, TerminationStatus.NO_GROUND_IMPACT)

    def test_numerical_divergence_detection(self) -> None:
        # Huge downward-like or huge positive wind + extreme step triggers divergence or non-impact
        cfg = SimulationConfig(
            speed=50.0,
            angle_deg=45.0,
            mass=1e-9,
            diameter=1.0,
            drag_coeff=10.0,
            air_resistance=True,
            wind_x=1e6,
            fixed_step=0.5,
            max_steps=500,
        )
        with self.assertRaises(IntegrationError) as ctx:
            solve_numerical(cfg)
        self.assertIn(
            ctx.exception.status,
            (TerminationStatus.NUMERICAL_DIVERGENCE, TerminationStatus.INVALID_NUMERICAL_STATE),
        )

    def test_aerodynamic_drag_and_work_energy_theorem(self) -> None:
        base = dict(speed=50.0, angle_deg=45.0, mass=0.145, diameter=0.074, drag_coeff=0.47)
        vacuum = run_simulation(SimulationConfig(**base, air_resistance=False))
        drag_still = run_simulation(SimulationConfig(**base, air_resistance=True, buoyancy=False))

        self.assertLess(drag_still.range_x, vacuum.range_x)
        self.assertLess(drag_still.max_height, vacuum.max_height)
        self.assertLess(drag_still.impact_speed, vacuum.impact_speed)
        self.assertLess(drag_still.drag_work, 0.0)
        self.assertLess(drag_still.mechanical_energy_change, 0.0)
        self.assertAlmostEqual(drag_still.magnus_work, 0.0, places=9)
        self.assertAlmostEqual(drag_still.buoyancy_work, 0.0, places=9)
        # Work-energy theorem: delta_E_mech == W_drag + W_buoy + W_magnus
        self.assertAlmostEqual(drag_still.energy_balance_residual, 0.0, places=4)

    def test_tailwind_transfers_positive_drag_work(self) -> None:
        # Strong tailwind faster than launch horizontal speed accelerates projectile via drag
        cfg = SimulationConfig(
            speed=10.0,
            angle_deg=45.0,
            mass=0.05,
            diameter=0.10,
            drag_coeff=0.5,
            air_resistance=True,
            buoyancy=False,
            wind_x=40.0,
        )
        res = run_simulation(cfg)
        self.assertGreater(res.drag_work, 0.0)
        self.assertGreater(res.mechanical_energy_change, 0.0)
        self.assertAlmostEqual(res.energy_balance_residual, 0.0, places=4)

    def test_buoyancy_and_magnus_work_consistency(self) -> None:
        cfg = SimulationConfig(
            speed=20.0,
            angle_deg=35.0,
            mass=0.0027,
            diameter=0.040,
            drag_coeff=0.47,
            air_resistance=True,
            buoyancy=True,
            spin_rpm=2000.0,
            wind_x=0.0,
        )
        res = run_simulation(cfg)
        # In still air, Magnus force is strictly perpendicular to velocity -> zero work!
        self.assertAlmostEqual(res.magnus_work, 0.0, places=6)
        # Buoyancy acts upward (+y) and net vertical displacement y_f - y_0 == 0 -> ~0 net work
        self.assertAlmostEqual(res.buoyancy_work, 0.0, places=5)
        self.assertAlmostEqual(res.energy_balance_residual, 0.0, places=4)

        # Elevated launch -> net downward displacement -> buoyancy does negative work
        cfg_elev = SimulationConfig(
            speed=20.0,
            angle_deg=15.0,
            launch_height=30.0,
            mass=0.0027,
            diameter=0.040,
            air_resistance=True,
            buoyancy=True,
        )
        res_elev = run_simulation(cfg_elev)
        self.assertLess(res_elev.buoyancy_work, 0.0)
        self.assertAlmostEqual(res_elev.energy_balance_residual, 0.0, places=4)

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

    def test_quintic_hermite_interpolation_consistency(self) -> None:
        cfg = SimulationConfig(speed=35.0, angle_deg=40.0, launch_height=5.0, air_resistance=True)
        res = run_simulation(cfg)

        # Exact endpoint recovery & clamping
        s_before = res.state_at(-5.0)
        self.assertAlmostEqual(s_before.t, 0.0, places=9)
        self.assertAlmostEqual(s_before.x, 0.0, places=6)
        self.assertAlmostEqual(s_before.y, 5.0, places=6)

        s_after = res.state_at(res.flight_time + 10.0)
        self.assertAlmostEqual(s_after.t, res.flight_time, places=9)
        self.assertAlmostEqual(s_after.x, res.range_x, places=6)
        self.assertAlmostEqual(s_after.y, 0.0, places=6)

        # Derivative consistency inside an interior interval: v == dp/dt, a == dv/dt
        t_mid = 0.5 * res.flight_time
        eps = 1e-5
        sm = res.state_at(t_mid - eps)
        s0 = res.state_at(t_mid)
        sp = res.state_at(t_mid + eps)

        num_vx = (sp.x - sm.x) / (2.0 * eps)
        num_vy = (sp.y - sm.y) / (2.0 * eps)
        num_ax = (sp.vx - sm.vx) / (2.0 * eps)
        num_ay = (sp.vy - sm.vy) / (2.0 * eps)

        self.assertAlmostEqual(s0.vx, num_vx, places=4)
        self.assertAlmostEqual(s0.vy, num_vy, places=4)
        self.assertAlmostEqual(s0.ax, num_ax, places=3)
        self.assertAlmostEqual(s0.ay, num_ay, places=3)

    def test_interpolation_tiny_interval_and_exact_samples(self) -> None:
        cfg = SimulationConfig(speed=25.0, angle_deg=45.0, air_resistance=False)
        res = solve_analytical(cfg, num_samples=10)
        # Check exact sample point recovery
        idx = 4
        s_exact = res.state_at(res.times[idx])
        self.assertAlmostEqual(s_exact.x, res.xs[idx], places=9)
        self.assertAlmostEqual(s_exact.y, res.ys[idx], places=9)
        self.assertAlmostEqual(s_exact.vx, res.vxs[idx], places=9)
        self.assertAlmostEqual(s_exact.vy, res.vys[idx], places=9)

        # Inject an ultra-short interval dt = 1e-11 and verify stability (no ZeroDivisionError/NaN)
        res.times.insert(5, res.times[4] + 1e-11)
        res.xs.insert(5, res.xs[4] + 1e-10)
        res.ys.insert(5, res.ys[4] + 1e-10)
        res.vxs.insert(5, res.vxs[4])
        res.vys.insert(5, res.vys[4])
        res.axs.insert(5, res.axs[4])
        res.ays.insert(5, res.ays[4])
        res.drag_works.insert(5, 0.0)
        res.buoyancy_works.insert(5, 0.0)
        res.magnus_works.insert(5, 0.0)

        s_tiny = res.state_at(res.times[4] + 5e-12)
        self.assertTrue(all(math.isfinite(v) for v in (s_tiny.x, s_tiny.y, s_tiny.vx, s_tiny.vy, s_tiny.ax, s_tiny.ay)))

    def test_rk45_vacuum_short_and_long_against_analytical(self) -> None:
        # Short trajectory (~0.02 s)
        short_cfg = SimulationConfig(
            speed=0.3, angle_deg=20.0, air_resistance=False, solver=SolverMethod.RK45
        )
        exact_short = solve_analytical(short_cfg)
        rk45_short = solve_rk45(short_cfg)
        self.assertEqual(rk45_short.solver_used, "rk45")
        self.assertAlmostEqual(rk45_short.range_x, exact_short.range_x, places=7)
        self.assertAlmostEqual(rk45_short.flight_time, exact_short.flight_time, places=7)

        # Long trajectory (~100 km range)
        long_cfg = SimulationConfig(
            speed=1000.0, angle_deg=45.0, launch_height=200.0, air_resistance=False, solver=SolverMethod.RK45
        )
        exact_long = solve_analytical(long_cfg)
        rk45_long = solve_rk45(long_cfg)
        self.assertAlmostEqual(rk45_long.range_x, exact_long.range_x, places=3)
        self.assertAlmostEqual(rk45_long.max_height, exact_long.max_height, places=3)
        self.assertAlmostEqual(rk45_long.flight_time, exact_long.flight_time, places=5)

    def test_rk45_progressive_tolerance_convergence(self) -> None:
        base = dict(
            speed=120.0,
            angle_deg=42.0,
            launch_height=15.0,
            mass=0.145,
            diameter=0.074,
            drag_coeff=0.35,
            wind_x=-6.0,
            spin_rpm=1800.0,
            air_resistance=True,
            isa_atmosphere=True,
            altitude_gravity=True,
            solver=SolverMethod.RK45,
        )
        ref = solve_rk45(SimulationConfig(**base, rtol=1e-11, atol=1e-13))

        errors = []
        for rtol, atol in [(1e-3, 1e-5), (1e-5, 1e-7), (1e-7, 1e-9), (1e-9, 1e-11)]:
            res = solve_rk45(SimulationConfig(**base, rtol=rtol, atol=atol))
            errors.append(abs(res.range_x - ref.range_x))

        # Tightening tolerances reduces error monotonically toward zero
        self.assertGreater(errors[0], errors[2])
        self.assertLess(errors[-1], 1e-6)

        # RK45 default tolerance (rtol=1e-7, atol=1e-9) achieves sub-millimeter agreement
        # (< 1e-5 relative error) with fine RK4 while using far fewer steps.
        rk4_base = {k: v for k, v in base.items() if k != "solver"}
        rk4_fine = solve_numerical(SimulationConfig(**rk4_base, solver=SolverMethod.RK4, fixed_step=0.0005))
        rk45_def = solve_rk45(SimulationConfig(**base))
        self.assertLess(rk45_def.steps_taken, rk4_fine.steps_taken // 10)
        self.assertAlmostEqual(rk45_def.range_x, rk4_fine.range_x, delta=1e-3)
        self.assertAlmostEqual(rk45_def.max_height, rk4_fine.max_height, delta=1e-3)
        self.assertAlmostEqual(rk45_def.flight_time, rk4_fine.flight_time, delta=1e-4)

    def test_rk45_tolerance_not_met_and_cancellation(self) -> None:
        # Impossible tolerance at moderate min_step where state remains bounded -> TOLERANCE_NOT_MET
        cfg_tol = SimulationConfig(
            speed=40.0,
            angle_deg=45.0,
            mass=0.5,
            diameter=0.10,
            drag_coeff=0.47,
            air_resistance=True,
            rtol=1e-14,
            atol=1e-14,
            min_step=0.05,
            max_step=0.5,
            solver=SolverMethod.RK45,
        )
        with self.assertRaises(IntegrationError) as ctx:
            solve_rk45(cfg_tol)
        self.assertEqual(ctx.exception.status, TerminationStatus.TOLERANCE_NOT_MET)

        # Cancellation callback
        cfg_cancel = SimulationConfig(speed=500.0, angle_deg=45.0, air_resistance=True, rtol=1e-10, atol=1e-12)
        with self.assertRaises(IntegrationError) as ctx_cancel:
            solve_rk45(cfg_cancel, cancel_check=lambda: True)
        self.assertEqual(ctx_cancel.exception.status, TerminationStatus.CANCELLED)

    def test_near_vertical_and_exact_vertical_launches(self) -> None:
        for angle in (89.99, 90.0):
            cfg = SimulationConfig(speed=40.0, angle_deg=angle, air_resistance=True, solver=SolverMethod.RK45)
            res = run_simulation(cfg)
            self.assertEqual(res.status, TerminationStatus.IMPACT)
            self.assertGreater(res.max_height, 0.0)
            self.assertGreater(res.flight_time, 0.0)
            if angle == 90.0:
                self.assertAlmostEqual(res.range_x, 0.0, places=9)


if __name__ == "__main__":
    unittest.main()
