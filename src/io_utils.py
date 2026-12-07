"""
Serialization, CSV export, and parameter-sweep utilities for Projectile Motion Studio.

Kept strictly independent of PySide6 so experiments and exports can be tested
and reused headlessly.
"""

from __future__ import annotations

import csv
import json
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.physics import (
    DragModel,
    SimulationConfig,
    SimulationError,
    SimulationResult,
    SolverMethod,
    TerminationStatus,
    run_simulation,
    validate_config,
)
from src.version import APP_NAME, APP_VERSION

CONFIG_SCHEMA_VERSION = 1

SWEEPABLE_PARAMETERS: dict[str, tuple[str, str]] = {
    "angle_deg": ("Launch angle", "°"),
    "speed": ("Initial speed", "m/s"),
    "drag_coeff": ("Drag coefficient", ""),
    "wind_x": ("Horizontal wind", "m/s"),
    "gravity": ("Surface gravity", "m/s²"),
    "spin_rpm": ("Spin rate", "RPM"),
}


def config_to_dict(config: SimulationConfig, name: str = "Custom Experiment") -> dict[str, Any]:
    """Serialize a SimulationConfig into a versioned JSON-compatible dictionary."""
    return {
        "schema_version": CONFIG_SCHEMA_VERSION,
        "app_name": APP_NAME,
        "app_version": APP_VERSION,
        "experiment_name": name,
        "parameters": {
            "speed": config.speed,
            "angle_deg": config.angle_deg,
            "launch_height": config.launch_height,
            "gravity": config.gravity,
            "planet_radius": config.planet_radius,
            "mass": config.mass,
            "diameter": config.diameter,
            "drag_coeff": config.drag_coeff,
            "drag_model": config.drag_model.value,
            "air_resistance": config.air_resistance,
            "isa_atmosphere": config.isa_atmosphere,
            "altitude_gravity": config.altitude_gravity,
            "buoyancy": config.buoyancy,
            "wind_x": config.wind_x,
            "wind_y": config.wind_y,
            "spin_rpm": config.spin_rpm,
            "solver": config.solver.value,
            "rtol": config.rtol,
            "atol": config.atol,
            "min_step": config.min_step,
            "max_step": config.max_step,
            "fixed_step": config.fixed_step,
            "max_steps": config.max_steps,
            "max_sim_time": config.max_sim_time,
        },
    }


def config_from_dict(payload: dict[str, Any]) -> SimulationConfig:
    """Deserialize and validate a versioned experiment configuration dictionary."""
    if not isinstance(payload, dict):
        raise ValueError("Configuration root must be a JSON object.")

    schema_ver = payload.get("schema_version")
    if schema_ver != CONFIG_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported configuration schema_version={schema_ver!r}; expected {CONFIG_SCHEMA_VERSION}."
        )

    params = payload.get("parameters")
    if not isinstance(params, dict):
        raise ValueError("Configuration must contain a 'parameters' object.")

    defaults = SimulationConfig()

    def _get_num(key: str, default: float) -> float:
        val = params.get(key, default)
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError(f"Parameter '{key}' must be a number.")
        return float(val)

    def _get_int(key: str, default: int) -> int:
        val = params.get(key, default)
        if isinstance(val, bool) or not isinstance(val, int):
            raise ValueError(f"Parameter '{key}' must be an integer.")
        return int(val)

    def _get_bool(key: str, default: bool) -> bool:
        val = params.get(key, default)
        if not isinstance(val, bool):
            raise ValueError(f"Parameter '{key}' must be a boolean.")
        return val

    try:
        drag_model = DragModel(params.get("drag_model", defaults.drag_model.value))
    except ValueError as exc:
        raise ValueError(f"Invalid drag_model: {params.get('drag_model')!r}") from exc

    try:
        solver = SolverMethod(params.get("solver", defaults.solver.value))
    except ValueError as exc:
        raise ValueError(f"Invalid solver: {params.get('solver')!r}") from exc

    cfg = SimulationConfig(
        speed=_get_num("speed", defaults.speed),
        angle_deg=_get_num("angle_deg", defaults.angle_deg),
        launch_height=_get_num("launch_height", defaults.launch_height),
        gravity=_get_num("gravity", defaults.gravity),
        planet_radius=_get_num("planet_radius", defaults.planet_radius),
        mass=_get_num("mass", defaults.mass),
        diameter=_get_num("diameter", defaults.diameter),
        drag_coeff=_get_num("drag_coeff", defaults.drag_coeff),
        drag_model=drag_model,
        air_resistance=_get_bool("air_resistance", defaults.air_resistance),
        isa_atmosphere=_get_bool("isa_atmosphere", defaults.isa_atmosphere),
        altitude_gravity=_get_bool("altitude_gravity", defaults.altitude_gravity),
        buoyancy=_get_bool("buoyancy", defaults.buoyancy),
        wind_x=_get_num("wind_x", defaults.wind_x),
        wind_y=_get_num("wind_y", defaults.wind_y),
        spin_rpm=_get_num("spin_rpm", defaults.spin_rpm),
        solver=solver,
        rtol=_get_num("rtol", defaults.rtol),
        atol=_get_num("atol", defaults.atol),
        min_step=_get_num("min_step", defaults.min_step),
        max_step=_get_num("max_step", defaults.max_step),
        fixed_step=_get_num("fixed_step", defaults.fixed_step),
        max_steps=_get_int("max_steps", defaults.max_steps),
        max_sim_time=_get_num("max_sim_time", defaults.max_sim_time),
    )

    err = validate_config(cfg)
    if err is not None:
        raise ValueError(err)
    return cfg


def save_config_json(path: Path | str, config: SimulationConfig, name: str = "Custom Experiment") -> None:
    """Write a validated SimulationConfig to a JSON file."""
    err = validate_config(config)
    if err is not None:
        raise ValueError(err)
    target = Path(path)
    payload = config_to_dict(config, name=name)
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def load_config_json(path: Path | str) -> SimulationConfig:
    """Load and strictly validate a SimulationConfig from a JSON file."""
    target = Path(path)
    raw = target.read_text(encoding="utf-8")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON file: {exc}") from exc
    return config_from_dict(payload)


def export_trajectory_csv(path: Path | str, result: SimulationResult) -> None:
    """
    Export a completed simulation trajectory with full physical metadata,
    solver settings, energy accounting, and SI-labeled time-series columns.
    """
    if result.status != TerminationStatus.IMPACT:
        raise ValueError("Cannot export incomplete or failed simulation results.")

    cfg = result.config
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    target = Path(path)

    metadata_lines = [
        f"# application: {APP_NAME} v{APP_VERSION}",
        f"# exported_utc: {timestamp}",
        f"# status: {result.status.value} ({result.status_message})",
        f"# solver: {result.solver_used} | steps_taken={result.steps_taken} | rejected_steps={result.rejected_steps}",
        f"# tolerances: rtol={cfg.rtol:g}, atol={cfg.atol:g}, min_step={cfg.min_step:g} s, max_step={cfg.max_step:g} s",
        (
            f"# models: air_resistance={cfg.air_resistance}, drag_model={cfg.drag_model.value}, "
            f"atmosphere={'ISA-1976 (0-86 km)' if cfg.isa_atmosphere else 'constant-1.225'}, "
            f"altitude_gravity={cfg.altitude_gravity}, buoyancy={cfg.buoyancy}"
        ),
        (
            f"# initial_conditions: speed={cfg.speed} m/s, angle={cfg.angle_deg} deg, "
            f"launch_height={cfg.launch_height} m, mass={cfg.mass} kg, diameter={cfg.diameter} m, cd={cfg.drag_coeff}"
        ),
        (
            f"# environment: gravity={cfg.gravity} m/s^2, planet_radius={cfg.planet_radius} m, "
            f"wind_x={cfg.wind_x} m/s, wind_y={cfg.wind_y} m/s, spin_rpm={cfg.spin_rpm} RPM"
        ),
        (
            f"# summary: range={result.range_x:.6f} m, max_height={result.max_height:.6f} m, "
            f"flight_time={result.flight_time:.6f} s, impact_speed={result.impact_speed:.6f} m/s, "
            f"impact_angle={result.impact_angle_deg:.4f} deg"
        ),
        (
            f"# energy_J: delta_E_mech={result.mechanical_energy_change:.6f}, "
            f"W_drag={result.drag_work:.6f}, W_buoyancy={result.buoyancy_work:.6f}, "
            f"W_magnus={result.magnus_work:.6f}, balance_residual={result.energy_balance_residual:.6e}"
        ),
    ]

    headers = [
        "t (s)",
        "x (m)",
        "y (m)",
        "vx (m/s)",
        "vy (m/s)",
        "speed (m/s)",
        "ax (m/s^2)",
        "ay (m/s^2)",
        "air_density (kg/m^3)",
        "kinetic_energy (J)",
        "potential_energy (J)",
        "mechanical_energy (J)",
        "drag_work (J)",
        "buoyancy_work (J)",
        "magnus_work (J)",
    ]

    with target.open("w", newline="", encoding="utf-8") as f:
        for line in metadata_lines:
            f.write(line + "\n")
        writer = csv.writer(f)
        writer.writerow(headers)
        for t in result.times:
            st = result.state_at(t)
            writer.writerow(
                [
                    f"{st.t:.8f}",
                    f"{st.x:.6f}",
                    f"{st.y:.6f}",
                    f"{st.vx:.6f}",
                    f"{st.vy:.6f}",
                    f"{st.speed:.6f}",
                    f"{st.ax:.6f}",
                    f"{st.ay:.6f}",
                    f"{st.air_density:.6e}",
                    f"{st.kinetic_energy:.6f}",
                    f"{st.potential_energy:.6f}",
                    f"{st.mechanical_energy:.6f}",
                    f"{st.drag_work:.6f}",
                    f"{st.buoyancy_work:.6f}",
                    f"{st.magnus_work:.6f}",
                ]
            )


def run_parameter_sweep(
    base_config: SimulationConfig,
    param_name: str,
    start: float,
    stop: float,
    count: int,
) -> list[tuple[float, SimulationResult | None, str | None]]:
    """
    Sweep a single parameter linearly from start to stop over `count` steps.
    Returns list of (param_value, result_or_none, error_message_or_none).
    """
    if param_name not in SWEEPABLE_PARAMETERS:
        raise ValueError(f"Unsupported sweep parameter: {param_name!r}")
    if count < 2 or count > 50:
        raise ValueError("Sweep point count must be between 2 and 50.")

    outcomes: list[tuple[float, SimulationResult | None, str | None]] = []
    for i in range(count):
        val = start + (stop - start) * i / (count - 1)
        cfg = replace(base_config, **{param_name: val})
        try:
            res = run_simulation(cfg)
            outcomes.append((val, res, None))
        except SimulationError as exc:
            outcomes.append((val, None, exc.message))
    return outcomes
