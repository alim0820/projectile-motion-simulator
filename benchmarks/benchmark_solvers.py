"""
Performance and accuracy benchmarks for Projectile Motion Studio solvers.

Run independently from unit tests:
    python -m benchmarks.benchmark_solvers
"""

from __future__ import annotations

import time

from src.physics import PRESETS, DragModel, SimulationConfig, SolverMethod, solve_rk45, solve_numerical


def benchmark_scenario(name: str, cfg: SimulationConfig) -> None:
    """Measure step count, wall-clock execution time, and accuracy vs tight RK45 reference."""
    ref_cfg = SimulationConfig(
        **{**cfg.__dict__, "solver": SolverMethod.RK45, "rtol": 1e-11, "atol": 1e-13}
    )
    t0 = time.perf_counter()
    ref = solve_rk45(ref_cfg)
    ref_ms = (time.perf_counter() - t0) * 1000.0

    print(f"\n=== {name} (Range={ref.range_x:.3f} m, Flight={ref.flight_time:.3f} s) ===")
    print(f"  Reference RK45 (1e-11): {ref_ms:7.2f} ms | steps={ref.steps_taken:6d} | rejected={ref.rejected_steps}")

    variants = [
        ("RK45 (rtol=1e-5)", SimulationConfig(**{**cfg.__dict__, "solver": SolverMethod.RK45, "rtol": 1e-5, "atol": 1e-7})),
        ("RK45 (rtol=1e-7)", SimulationConfig(**{**cfg.__dict__, "solver": SolverMethod.RK45, "rtol": 1e-7, "atol": 1e-9})),
        ("RK45 (rtol=1e-9)", SimulationConfig(**{**cfg.__dict__, "solver": SolverMethod.RK45, "rtol": 1e-9, "atol": 1e-11})),
        ("RK4  (dt=0.005s)", SimulationConfig(**{**cfg.__dict__, "solver": SolverMethod.RK4, "fixed_step": 0.005})),
        ("RK4  (dt=0.001s)", SimulationConfig(**{**cfg.__dict__, "solver": SolverMethod.RK4, "fixed_step": 0.001})),
    ]
    for label, vcfg in variants:
        start = time.perf_counter()
        res = solve_rk45(vcfg) if vcfg.solver == SolverMethod.RK45 else solve_numerical(vcfg)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        err_m = abs(res.range_x - ref.range_x)
        print(
            f"  {label:18s}: {elapsed_ms:7.2f} ms | steps={res.steps_taken:6d} | "
            f"range_err={err_m:9.3e} m | energy_res={abs(res.energy_balance_residual):.3e} J"
        )


def main() -> None:
    baseball = PRESETS["Baseball"]
    benchmark_scenario(
        "Baseball with Spin & Headwind",
        SimulationConfig(
            speed=baseball.speed,
            angle_deg=baseball.angle_deg,
            mass=baseball.mass,
            diameter=baseball.diameter,
            drag_coeff=baseball.drag_coeff,
            spin_rpm=baseball.spin_rpm,
            wind_x=-5.0,
            air_resistance=True,
            isa_atmosphere=True,
        ),
    )

    shell = PRESETS["Artillery Shell"]
    benchmark_scenario(
        "High-Altitude Artillery Shell (ISA 1976 + g(y))",
        SimulationConfig(
            speed=shell.speed,
            angle_deg=shell.angle_deg,
            mass=shell.mass,
            diameter=shell.diameter,
            drag_coeff=shell.drag_coeff,
            air_resistance=True,
            isa_atmosphere=True,
            altitude_gravity=True,
        ),
    )

    ping = PRESETS["Ping Pong Ball"]
    benchmark_scenario(
        "Ping Pong Ball (Strong Drag + Buoyancy + Morrison)",
        SimulationConfig(
            speed=ping.speed,
            angle_deg=ping.angle_deg,
            mass=ping.mass,
            diameter=ping.diameter,
            drag_coeff=ping.drag_coeff,
            drag_model=DragModel.MORRISON_SPHERE,
            spin_rpm=ping.spin_rpm,
            air_resistance=True,
            isa_atmosphere=True,
            buoyancy=True,
        ),
    )


if __name__ == "__main__":
    main()
