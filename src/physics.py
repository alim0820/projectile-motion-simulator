"""
Realistic 2D Projectile Motion Physics Engine.

Implements:
- Analytical kinematics for ideal (vacuum, uniform gravity) motion
- Fixed-step 4th-order Runge-Kutta (RK4) integration with ground-frame work tracking
- Explicit termination statuses and failure reporting (never returns partial airborne endpoints)
- Quintic Hermite state interpolation with consistent first and second derivatives
- Comprehensive physical and numerical configuration validation
"""

from __future__ import annotations

import bisect
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum

from src.atmosphere import (
    EARTH_RADIUS,
    ISA_MAX_GEOMETRIC_ALT_M,
    PLANET_GRAVITY,
    PLANET_PRESETS,
    SEA_LEVEL_DENSITY,
    SEA_LEVEL_TEMP,
    STANDARD_GRAVITY,
    isa_atmosphere_state,
    sutherland_viscosity,
)


# Numerical safety bounds
MAX_POSITION_MAGNITUDE_M: float = 1.0e12
MAX_SPEED_MAGNITUDE_MS: float = 1.0e9
DEFAULT_MAX_SIM_TIME_S: float = 36_000.0
DEFAULT_MAX_STEPS: int = 250_000
MORRISON_RE_MAX: float = 1.0e6
MORRISON_RE_MIN: float = 1.0e-6


class TerminationStatus(str, Enum):
    """Explicit outcome status of a simulation run."""

    IMPACT = "impact"
    MAX_STEPS_REACHED = "max_steps_reached"
    NUMERICAL_DIVERGENCE = "numerical_divergence"
    INVALID_NUMERICAL_STATE = "invalid_numerical_state"
    NO_GROUND_IMPACT = "no_ground_impact"
    TOLERANCE_NOT_MET = "tolerance_not_met"
    INVALID_CONFIG = "invalid_config"
    CANCELLED = "cancelled"
    INTEGRATION_FAILED = "integration_failed"


class SolverMethod(str, Enum):
    """Available ODE integration strategies."""

    AUTO = "auto"
    RK45 = "rk45"
    RK4 = "rk4"


class DragModel(str, Enum):
    """Aerodynamic drag coefficient model."""

    CONSTANT = "constant"
    MORRISON_SPHERE = "morrison_sphere"


class SimulationError(Exception):
    """Base exception for explicit simulation failures with structured status."""

    def __init__(self, status: TerminationStatus, message: str, steps_taken: int = 0) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.steps_taken = steps_taken


class InvalidConfigError(SimulationError, ValueError):
    """Raised when simulation parameters fail physical or numerical validation."""

    def __init__(self, message: str) -> None:
        super().__init__(TerminationStatus.INVALID_CONFIG, message, steps_taken=0)


class IntegrationError(SimulationError, RuntimeError):
    """Raised when numerical integration fails before detecting a valid ground impact."""


@dataclass(frozen=True)
class ProjectilePreset:
    """Predefined physical properties for real-world projectiles."""

    name: str
    mass: float          # kg
    diameter: float      # m
    drag_coeff: float    # dimensionless
    speed: float         # m/s
    angle_deg: float     # degrees
    spin_rpm: float = 0.0


PRESETS: dict[str, ProjectilePreset] = {
    "Custom": ProjectilePreset("Custom", mass=1.0, diameter=0.10, drag_coeff=0.47, speed=30.0, angle_deg=45.0, spin_rpm=0.0),
    "Baseball": ProjectilePreset("Baseball", mass=0.145, diameter=0.074, drag_coeff=0.35, speed=42.0, angle_deg=35.0, spin_rpm=1800.0),
    "Golf Ball": ProjectilePreset("Golf Ball", mass=0.0459, diameter=0.0427, drag_coeff=0.25, speed=70.0, angle_deg=14.0, spin_rpm=2800.0),
    "Soccer Ball": ProjectilePreset("Soccer Ball", mass=0.430, diameter=0.220, drag_coeff=0.25, speed=28.0, angle_deg=30.0, spin_rpm=400.0),
    "Cannonball": ProjectilePreset("Cannonball", mass=5.44, diameter=0.110, drag_coeff=0.47, speed=120.0, angle_deg=45.0, spin_rpm=0.0),
    "Artillery Shell": ProjectilePreset("Artillery Shell", mass=45.0, diameter=0.155, drag_coeff=0.18, speed=550.0, angle_deg=45.0, spin_rpm=0.0),
    "Ping Pong Ball": ProjectilePreset("Ping Pong Ball", mass=0.0027, diameter=0.040, drag_coeff=0.47, speed=18.0, angle_deg=35.0, spin_rpm=3000.0),
}


@dataclass(frozen=True)
class SimulationConfig:
    """Complete physical and numerical configuration for a 2D projectile simulation."""

    speed: float = 30.0
    angle_deg: float = 45.0
    launch_height: float = 0.0
    gravity: float = STANDARD_GRAVITY
    mass: float = 1.0
    diameter: float = 0.10
    drag_coeff: float = 0.47
    drag_model: DragModel = DragModel.CONSTANT
    air_resistance: bool = True
    isa_atmosphere: bool = True
    altitude_gravity: bool = False
    buoyancy: bool = True
    wind_x: float = 0.0
    wind_y: float = 0.0
    spin_rpm: float = 0.0
    planet_radius: float = EARTH_RADIUS
    solver: SolverMethod = SolverMethod.AUTO
    rtol: float = 1e-7
    atol: float = 1e-9
    min_step: float = 1e-8
    max_step: float = 0.5
    fixed_step: float = 0.0
    max_steps: int = DEFAULT_MAX_STEPS
    max_sim_time: float = DEFAULT_MAX_SIM_TIME_S

    @property
    def radius(self) -> float:
        return self.diameter * 0.5

    @property
    def area(self) -> float:
        return math.pi * self.radius ** 2

    @property
    def volume(self) -> float:
        return (4.0 / 3.0) * math.pi * self.radius ** 3

    @property
    def spin_rad_s(self) -> float:
        """Angular velocity in rad/s (positive = counter-clockwise / backspin)."""
        return self.spin_rpm * (2.0 * math.pi / 60.0)


@dataclass(frozen=True)
class SimulationState:
    """Instantaneous physical state of the projectile at time t."""

    t: float
    x: float
    y: float
    vx: float
    vy: float
    speed: float
    ax: float
    ay: float
    air_density: float
    gravity_local: float
    kinetic_energy: float
    potential_energy: float
    mechanical_energy: float
    drag_work: float = 0.0
    buoyancy_work: float = 0.0
    magnus_work: float = 0.0


@dataclass
class SimulationResult:
    """Full trajectory data, energy accounting, and summary metrics from a completed run."""

    config: SimulationConfig
    status: TerminationStatus = TerminationStatus.IMPACT
    status_message: str = "Ground impact detected"
    solver_used: str = "analytical"
    steps_taken: int = 0
    rejected_steps: int = 0
    times: list[float] = field(default_factory=list)
    xs: list[float] = field(default_factory=list)
    ys: list[float] = field(default_factory=list)
    vxs: list[float] = field(default_factory=list)
    vys: list[float] = field(default_factory=list)
    axs: list[float] = field(default_factory=list)
    ays: list[float] = field(default_factory=list)
    drag_works: list[float] = field(default_factory=list)
    buoyancy_works: list[float] = field(default_factory=list)
    magnus_works: list[float] = field(default_factory=list)
    flight_time: float = 0.0
    range_x: float = 0.0
    max_height: float = 0.0
    time_to_apex: float = 0.0
    impact_speed: float = 0.0
    impact_angle_deg: float = 0.0
    max_speed: float = 0.0
    initial_kinetic_energy: float = 0.0
    final_kinetic_energy: float = 0.0
    initial_potential_energy: float = 0.0
    final_potential_energy: float = 0.0
    initial_mechanical_energy: float = 0.0
    final_mechanical_energy: float = 0.0
    drag_work: float = 0.0
    buoyancy_work: float = 0.0
    magnus_work: float = 0.0

    @property
    def mechanical_energy_change(self) -> float:
        """Net change in mechanical energy (E_final - E_initial) in Joules."""
        return self.final_mechanical_energy - self.initial_mechanical_energy

    @property
    def total_non_conservative_work(self) -> float:
        """Sum of work done by drag, buoyancy, and Magnus forces in the ground frame (J)."""
        return self.drag_work + self.buoyancy_work + self.magnus_work

    @property
    def energy_balance_residual(self) -> float:
        """Work-energy theorem residual: delta_E_mech - W_non_conservative (should be ~0)."""
        return self.mechanical_energy_change - self.total_non_conservative_work

    def sample_dense(self, num_points: int = 400) -> list[SimulationState]:
        """Generate uniformly spaced interpolated states across [0, flight_time] for plotting."""
        if num_points < 2 or self.flight_time <= 0.0:
            return [self.state_at(0.0), self.state_at(self.flight_time)]
        return [self.state_at(self.flight_time * i / (num_points - 1)) for i in range(num_points)]

    def state_at(self, t: float) -> SimulationState:
        """
        Interpolate the physical state at time t in [0, flight_time].

        Uses quintic Hermite interpolation on (p, v, a) when dt > 1e-8 so that:
        - position, velocity, and acceleration match exact endpoints at sample times,
        - velocity is the exact first time-derivative of the position polynomial,
        - acceleration is the exact second time-derivative of the position polynomial.
        Falls back to safe linear interpolation on ultra-short intervals (dt <= 1e-8)
        to avoid floating-point cancellation when dividing by dt^2.
        """
        if not self.times or len(self.times) < 2:
            raise ValueError("SimulationResult contains insufficient trajectory samples.")

        t_clamped = min(max(float(t), 0.0), self.flight_time)
        idx = bisect.bisect_right(self.times, t_clamped) - 1
        idx = max(0, min(idx, len(self.times) - 2))

        t0 = self.times[idx]
        t1 = self.times[idx + 1]
        dt = t1 - t0

        dw0 = self.drag_works[idx] if self.drag_works else 0.0
        dw1 = self.drag_works[idx + 1] if self.drag_works else 0.0
        bw0 = self.buoyancy_works[idx] if self.buoyancy_works else 0.0
        bw1 = self.buoyancy_works[idx + 1] if self.buoyancy_works else 0.0
        mw0 = self.magnus_works[idx] if self.magnus_works else 0.0
        mw1 = self.magnus_works[idx + 1] if self.magnus_works else 0.0

        # Exact endpoint recovery without division by dt
        if abs(t_clamped - t0) <= 1e-12:
            return self._build_state(
                t_clamped, self.xs[idx], self.ys[idx],
                self.vxs[idx], self.vys[idx], self.axs[idx], self.ays[idx],
                dw0, bw0, mw0,
            )
        if abs(t_clamped - t1) <= 1e-12:
            return self._build_state(
                t_clamped, self.xs[idx + 1], self.ys[idx + 1],
                self.vxs[idx + 1], self.vys[idx + 1], self.axs[idx + 1], self.ays[idx + 1],
                dw1, bw1, mw1,
            )

        if dt <= 1e-8:
            u = (t_clamped - t0) / dt if dt > 0.0 else 0.0
            x = self.xs[idx] + u * (self.xs[idx + 1] - self.xs[idx])
            y = max(0.0, self.ys[idx] + u * (self.ys[idx + 1] - self.ys[idx]))
            vx = self.vxs[idx] + u * (self.vxs[idx + 1] - self.vxs[idx])
            vy = self.vys[idx] + u * (self.vys[idx + 1] - self.vys[idx])
            ax = self.axs[idx] + u * (self.axs[idx + 1] - self.axs[idx])
            ay = self.ays[idx] + u * (self.ays[idx + 1] - self.ays[idx])
        else:
            u = (t_clamped - t0) / dt
            x, vx, ax = _quintic_hermite_eval(
                u, dt,
                self.xs[idx], self.vxs[idx], self.axs[idx],
                self.xs[idx + 1], self.vxs[idx + 1], self.axs[idx + 1],
            )
            y_raw, vy, ay = _quintic_hermite_eval(
                u, dt,
                self.ys[idx], self.vys[idx], self.ays[idx],
                self.ys[idx + 1], self.vys[idx + 1], self.ays[idx + 1],
            )
            # Only clamp numerical sub-millimeter undershoot very close to ground
            y = 0.0 if (-1e-9 < y_raw < 0.0) else max(0.0, y_raw)

        u = (t_clamped - t0) / dt if dt > 0.0 else 0.0
        dw = dw0 + u * (dw1 - dw0)
        bw = bw0 + u * (bw1 - bw0)
        mw = mw0 + u * (mw1 - mw0)
        return self._build_state(t_clamped, x, y, vx, vy, ax, ay, dw, bw, mw)

    def _build_state(
        self,
        t: float,
        x: float,
        y: float,
        vx: float,
        vy: float,
        ax: float,
        ay: float,
        drag_work: float,
        buoyancy_work: float,
        magnus_work: float,
    ) -> SimulationState:
        speed = math.hypot(vx, vy)
        rho = air_density(y, self.config)
        g_local = local_gravity(y, self.config)
        ke = 0.5 * self.config.mass * speed * speed
        pe = potential_energy(y, self.config)
        return SimulationState(
            t=t,
            x=x,
            y=y,
            vx=vx,
            vy=vy,
            speed=speed,
            ax=ax,
            ay=ay,
            air_density=rho,
            gravity_local=g_local,
            kinetic_energy=ke,
            potential_energy=pe,
            mechanical_energy=ke + pe,
            drag_work=drag_work,
            buoyancy_work=buoyancy_work,
            magnus_work=magnus_work,
        )


def _quintic_hermite_eval(
    u: float,
    dt: float,
    p0: float,
    v0: float,
    a0: float,
    p1: float,
    v1: float,
    a1: float,
) -> tuple[float, float, float]:
    """
    Evaluate a quintic Hermite polynomial p(t) and its exact first (dp/dt)
    and second (d^2p/dt^2) derivatives at normalized coordinate u in [0, 1].
    """
    u2 = u * u
    u3 = u2 * u
    u4 = u3 * u
    u5 = u4 * u
    dt2 = dt * dt

    # Basis functions
    h0 = 1.0 - 10.0 * u3 + 15.0 * u4 - 6.0 * u5
    h1 = u - 6.0 * u3 + 8.0 * u4 - 3.0 * u5
    h2 = 0.5 * u2 - 1.5 * u3 + 1.5 * u4 - 0.5 * u5
    h3 = 10.0 * u3 - 15.0 * u4 + 6.0 * u5
    h4 = -4.0 * u3 + 7.0 * u4 - 3.0 * u5
    h5 = 0.5 * u3 - u4 + 0.5 * u5

    # First derivatives wrt u
    dh0 = -30.0 * u2 + 60.0 * u3 - 30.0 * u4
    dh1 = 1.0 - 18.0 * u2 + 32.0 * u3 - 15.0 * u4
    dh2 = u - 4.5 * u2 + 6.0 * u3 - 2.5 * u4
    dh3 = 30.0 * u2 - 60.0 * u3 + 30.0 * u4
    dh4 = -12.0 * u2 + 28.0 * u3 - 15.0 * u4
    dh5 = 1.5 * u2 - 4.0 * u3 + 2.5 * u4

    # Second derivatives wrt u
    ddh0 = -60.0 * u + 180.0 * u2 - 120.0 * u3
    ddh1 = -36.0 * u + 96.0 * u2 - 60.0 * u3
    ddh2 = 1.0 - 9.0 * u + 18.0 * u2 - 10.0 * u3
    ddh3 = 60.0 * u - 180.0 * u2 + 120.0 * u3
    ddh4 = -24.0 * u + 84.0 * u2 - 60.0 * u3
    ddh5 = 3.0 * u - 12.0 * u2 + 10.0 * u3

    p = h0 * p0 + h1 * dt * v0 + h2 * dt2 * a0 + h3 * p1 + h4 * dt * v1 + h5 * dt2 * a1
    v = (dh0 * p0 + dh1 * dt * v0 + dh2 * dt2 * a0 + dh3 * p1 + dh4 * dt * v1 + dh5 * dt2 * a1) / dt
    a = (ddh0 * p0 + ddh1 * dt * v0 + ddh2 * dt2 * a0 + ddh3 * p1 + ddh4 * dt * v1 + ddh5 * dt2 * a1) / dt2
    return p, v, a


def local_gravity(y: float, config: SimulationConfig) -> float:
    """Compute gravitational acceleration (m/s^2) at altitude y (m)."""
    if not config.altitude_gravity:
        return config.gravity
    altitude = max(0.0, y)
    ratio = config.planet_radius / (config.planet_radius + altitude)
    return config.gravity * (ratio * ratio)


def potential_energy(y: float, config: SimulationConfig) -> float:
    """Compute gravitational potential energy (J) relative to y = 0."""
    altitude = max(0.0, y)
    if not config.altitude_gravity:
        return config.mass * config.gravity * altitude
    r = config.planet_radius
    return config.mass * config.gravity * (r * altitude) / (r + altitude)


def air_density(y: float, config: SimulationConfig) -> float:
    """
    Compute air density (kg/m^3) at geometric altitude y (m).

    Uses the 7-layer U.S. Standard Atmosphere (1976) up to 86,000 m when
    isa_atmosphere=True, or constant sea-level density (1.225 kg/m^3) otherwise.
    """
    if not config.air_resistance:
        return 0.0
    if not config.isa_atmosphere:
        return SEA_LEVEL_DENSITY
    return isa_atmosphere_state(y).density_kg_m3


def morrison_sphere_cd(reynolds: float) -> float:
    """
    Empirical drag coefficient correlation for a smooth sphere in incompressible
    uniform flow (Morrison, 2013), valid up to Re = 1e6.

    Re is clamped to [1e-6, 1e6] and the transition term is written as
    x^0.06 / (x^8 + 1) to prevent floating-point overflow at low Reynolds numbers.
    """
    re = min(max(float(reynolds), MORRISON_RE_MIN), MORRISON_RE_MAX)
    r5 = re / 5.0
    r_crit = re / 2.63e5
    r_high = re / 1.0e6
    return (
        24.0 / re
        + (2.6 * r5) / (1.0 + r5 ** 1.52)
        + (0.411 * (r_crit ** 0.06)) / ((r_crit ** 8.0) + 1.0)
        + (0.25 * r_high) / (1.0 + r_high)
    )


def effective_drag_coeff(y: float, v_rel: float, rho: float, config: SimulationConfig) -> float:
    """Compute effective aerodynamic drag coefficient C_d for the selected DragModel."""
    if config.drag_model == DragModel.CONSTANT:
        return config.drag_coeff
    if rho <= 0.0 or v_rel <= 1e-12:
        return config.drag_coeff
    mu = isa_atmosphere_state(y).dynamic_viscosity_pa_s if config.isa_atmosphere else sutherland_viscosity(SEA_LEVEL_TEMP)
    reynolds = (rho * v_rel * config.diameter) / mu
    return morrison_sphere_cd(reynolds)


def magnus_lift_coeff(spin_param: float) -> float:
    """
    Simplified empirical Magnus lift coefficient C_L(S) for a spinning sphere,
    where spin parameter S = |omega| * r / |v_rel|.

    Uses the smooth C^inf saturation model C_L = S / (2*S + 1) (saturating at 0.5)
    rather than a discontinuous clamp so adaptive RK45 step control remains smooth.
    Not a substitute for boundary-layer / surface-roughness CFD modeling.
    """
    if spin_param <= 0.0:
        return 0.0
    return spin_param / (2.0 * spin_param + 1.0)


def force_accelerations(
    y: float,
    vx: float,
    vy: float,
    config: SimulationConfig,
) -> tuple[float, float, float, float, float, float, float, float]:
    """
    Decompose net acceleration into physical force components (m/s^2):
    (ax_grav, ay_grav, ax_drag, ay_drag, ax_buoy, ay_buoy, ax_magnus, ay_magnus).
    """
    g = local_gravity(y, config)
    ax_grav, ay_grav = 0.0, -g
    ax_drag, ay_drag = 0.0, 0.0
    ax_buoy, ay_buoy = 0.0, 0.0
    ax_magnus, ay_magnus = 0.0, 0.0

    if not config.air_resistance:
        return ax_grav, ay_grav, ax_drag, ay_drag, ax_buoy, ay_buoy, ax_magnus, ay_magnus

    rho = air_density(y, config)
    if rho <= 0.0:
        return ax_grav, ay_grav, ax_drag, ay_drag, ax_buoy, ay_buoy, ax_magnus, ay_magnus

    if config.buoyancy:
        ay_buoy = (rho * config.volume * g) / config.mass

    v_rx = vx - config.wind_x
    v_ry = vy - config.wind_y
    v_rel = math.hypot(v_rx, v_ry)

    if v_rel > 1e-12:
        cd = effective_drag_coeff(y, v_rel, rho, config)
        drag_factor = 0.5 * rho * cd * config.area * v_rel / config.mass
        ax_drag = -drag_factor * v_rx
        ay_drag = -drag_factor * v_ry

        omega = config.spin_rad_s
        if abs(omega) > 1e-12:
            spin_param = abs(omega) * config.radius / v_rel
            cl = magnus_lift_coeff(spin_param)
            sign = 1.0 if omega > 0.0 else -1.0
            magnus_factor = sign * 0.5 * rho * cl * config.area * v_rel / config.mass
            ax_magnus = magnus_factor * (-v_ry)
            ay_magnus = magnus_factor * v_rx

    return ax_grav, ay_grav, ax_drag, ay_drag, ax_buoy, ay_buoy, ax_magnus, ay_magnus


def compute_acceleration(y: float, vx: float, vy: float, config: SimulationConfig) -> tuple[float, float]:
    """Compute total acceleration (ax, ay) from gravity, drag, Magnus lift, and buoyancy."""
    ax_g, ay_g, ax_d, ay_d, ax_b, ay_b, ax_m, ay_m = force_accelerations(y, vx, vy, config)
    return ax_g + ax_d + ax_b + ax_m, ay_g + ay_d + ay_b + ay_m


def _ode_rhs(
    y: float,
    vx: float,
    vy: float,
    config: SimulationConfig,
) -> tuple[float, float, float, float, float, float, float]:
    """
    Right-hand side of the 7D ODE system (x, y, vx, vy, W_drag, W_buoy, W_magnus).

    Power transferred to the projectile in the ground reference frame is
    P_i = F_i · v_ground = m * (a_i_x * vx + a_i_y * vy).
    """
    ax_g, ay_g, ax_d, ay_d, ax_b, ay_b, ax_m, ay_m = force_accelerations(y, vx, vy, config)
    ax = ax_g + ax_d + ax_b + ax_m
    ay = ay_g + ay_d + ay_b + ay_m

    m = config.mass
    p_drag = m * (ax_d * vx + ay_d * vy)
    p_buoy = m * (ax_b * vx + ay_b * vy)
    p_magnus = m * (ax_m * vx + ay_m * vy)
    return vx, vy, ax, ay, p_drag, p_buoy, p_magnus


def validate_config(config: SimulationConfig) -> str | None:
    """Return an error message if the configuration cannot produce a valid simulation."""
    finite_checks = (
        ("Initial speed", config.speed),
        ("Launch angle", config.angle_deg),
        ("Launch height", config.launch_height),
        ("Gravity", config.gravity),
        ("Mass", config.mass),
        ("Diameter", config.diameter),
        ("Drag coefficient", config.drag_coeff),
        ("Horizontal wind", config.wind_x),
        ("Vertical wind", config.wind_y),
        ("Spin rate", config.spin_rpm),
        ("Planet radius", config.planet_radius),
        ("Relative tolerance (rtol)", config.rtol),
        ("Absolute tolerance (atol)", config.atol),
        ("Minimum time step", config.min_step),
        ("Maximum time step", config.max_step),
        ("Fixed time step", config.fixed_step),
        ("Maximum simulation time", config.max_sim_time),
    )
    for name, val in finite_checks:
        if not isinstance(val, (int, float)) or isinstance(val, bool) or not math.isfinite(val):
            return f"{name} must be a finite number."

    if config.speed <= 0.0:
        return "Initial speed must be strictly positive."
    if not (-90.0 <= config.angle_deg <= 90.0):
        return "Launch angle must be between -90° and +90°."
    if config.launch_height < 0.0:
        return "Launch height cannot be negative."
    if config.gravity <= 0.0:
        return "Gravity must be strictly positive."
    if config.mass <= 0.0:
        return "Mass must be strictly positive."
    if config.diameter <= 0.0 or config.area <= 0.0 or not math.isfinite(config.area):
        return "Diameter and cross-sectional area must be strictly positive."
    if config.drag_coeff < 0.0:
        return "Drag coefficient cannot be negative."
    if config.planet_radius <= 0.0:
        return "Planetary radius must be strictly positive."
    if config.rtol <= 0.0 or config.atol <= 0.0:
        return "Integration tolerances (rtol, atol) must be strictly positive."
    if config.min_step <= 0.0 or config.max_step < config.min_step:
        return "Time-step bounds must satisfy 0 < min_step <= max_step."
    if config.fixed_step < 0.0:
        return "Fixed time step cannot be negative."
    if not isinstance(config.max_steps, int) or isinstance(config.max_steps, bool) or config.max_steps < 1:
        return "Maximum integration steps must be a positive integer."
    if config.max_sim_time <= 0.0:
        return "Maximum simulation time must be strictly positive."

    vy0 = config.speed * math.sin(math.radians(config.angle_deg))
    if config.launch_height == 0.0 and vy0 <= 1e-9:
        return "Launch angle must be > 0° when launching from ground level (y₀ = 0)."
    return None


def solve_analytical(config: SimulationConfig, num_samples: int = 500) -> SimulationResult:
    """Exact analytical solution for ideal 2D projectile motion (no air resistance, uniform g)."""
    error = validate_config(config)
    if error is not None:
        raise InvalidConfigError(error)

    rad = math.radians(config.angle_deg)
    vx0 = 0.0 if abs(abs(config.angle_deg) - 90.0) <= 1e-12 else config.speed * math.cos(rad)
    vy0 = config.speed * math.sin(rad)
    g = config.gravity
    y0 = config.launch_height

    flight_time = (vy0 + math.sqrt(vy0 * vy0 + 2.0 * g * y0)) / g
    time_to_apex = max(0.0, vy0 / g)
    max_height = y0 + (vy0 * vy0) / (2.0 * g) if vy0 > 0.0 else y0
    range_x = vx0 * flight_time

    times: list[float] = []
    xs: list[float] = []
    ys: list[float] = []
    vxs: list[float] = []
    vys: list[float] = []
    axs: list[float] = []
    ays: list[float] = []
    zeros: list[float] = []

    max_speed = 0.0
    for i in range(num_samples):
        t = flight_time * i / (num_samples - 1)
        x = vx0 * t
        y = max(0.0, y0 + vy0 * t - 0.5 * g * t * t)
        vy = vy0 - g * t
        spd = math.hypot(vx0, vy)
        if spd > max_speed:
            max_speed = spd
        times.append(t)
        xs.append(x)
        ys.append(y)
        vxs.append(vx0)
        vys.append(vy)
        axs.append(0.0)
        ays.append(-g)
        zeros.append(0.0)

    vy_impact = vy0 - g * flight_time
    impact_speed = math.hypot(vx0, vy_impact)
    impact_angle_deg = math.degrees(math.atan2(vy_impact, vx0))

    ke0 = 0.5 * config.mass * config.speed ** 2
    pe0 = potential_energy(y0, config)
    kef = 0.5 * config.mass * impact_speed ** 2
    pef = potential_energy(0.0, config)

    return SimulationResult(
        config=config,
        status=TerminationStatus.IMPACT,
        status_message="Exact analytical solution (ground impact)",
        solver_used="analytical",
        steps_taken=num_samples - 1,
        rejected_steps=0,
        times=times,
        xs=xs,
        ys=ys,
        vxs=vxs,
        vys=vys,
        axs=axs,
        ays=ays,
        drag_works=zeros.copy(),
        buoyancy_works=zeros.copy(),
        magnus_works=zeros.copy(),
        flight_time=flight_time,
        range_x=range_x,
        max_height=max_height,
        time_to_apex=time_to_apex,
        impact_speed=impact_speed,
        impact_angle_deg=impact_angle_deg,
        max_speed=max_speed,
        initial_kinetic_energy=ke0,
        final_kinetic_energy=kef,
        initial_potential_energy=pe0,
        final_potential_energy=pef,
        initial_mechanical_energy=ke0 + pe0,
        final_mechanical_energy=kef + pef,
        drag_work=0.0,
        buoyancy_work=0.0,
        magnus_work=0.0,
    )


def _rk4_step(
    state: tuple[float, float, float, float, float, float, float],
    dt: float,
    config: SimulationConfig,
) -> tuple[float, float, float, float, float, float, float]:
    """Advance 7D state (x, y, vx, vy, W_drag, W_buoy, W_magnus) by dt using RK4."""
    x, y, vx, vy, wd, wb, wm = state

    k1 = _ode_rhs(y, vx, vy, config)
    k2 = _ode_rhs(y + 0.5 * dt * k1[1], vx + 0.5 * dt * k1[2], vy + 0.5 * dt * k1[3], config)
    k3 = _ode_rhs(y + 0.5 * dt * k2[1], vx + 0.5 * dt * k2[2], vy + 0.5 * dt * k2[3], config)
    k4 = _ode_rhs(y + dt * k3[1], vx + dt * k3[2], vy + dt * k3[3], config)

    w = dt / 6.0
    return (
        x + w * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0]),
        y + w * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1]),
        vx + w * (k1[2] + 2.0 * k2[2] + 2.0 * k3[2] + k4[2]),
        vy + w * (k1[3] + 2.0 * k2[3] + 2.0 * k3[3] + k4[3]),
        wd + w * (k1[4] + 2.0 * k2[4] + 2.0 * k3[4] + k4[4]),
        wb + w * (k1[5] + 2.0 * k2[5] + 2.0 * k3[5] + k4[5]),
        wm + w * (k1[6] + 2.0 * k2[6] + 2.0 * k3[6] + k4[6]),
    )


def _check_numerical_health(
    state: tuple[float, ...],
    steps_taken: int,
) -> None:
    """Validate that all numerical state entries are finite and bounded."""
    for val in state:
        if not math.isfinite(val):
            raise IntegrationError(
                TerminationStatus.INVALID_NUMERICAL_STATE,
                "Numerical integration produced a non-finite value (NaN or Inf).",
                steps_taken=steps_taken,
            )

    x, y, vx, vy = state[0], state[1], state[2], state[3]
    if abs(x) > MAX_POSITION_MAGNITUDE_M or abs(y) > MAX_POSITION_MAGNITUDE_M:
        raise IntegrationError(
            TerminationStatus.NUMERICAL_DIVERGENCE,
            "Projectile position diverged beyond physical bounds (> 1e12 m).",
            steps_taken=steps_taken,
        )
    if math.hypot(vx, vy) > MAX_SPEED_MAGNITUDE_MS:
        raise IntegrationError(
            TerminationStatus.NUMERICAL_DIVERGENCE,
            "Projectile speed diverged beyond physical bounds (> 1e9 m/s).",
            steps_taken=steps_taken,
        )


# Dormand-Prince RK45 Butcher tableau coefficients
_DP_A21 = 1.0 / 5.0
_DP_A31, _DP_A32 = 3.0 / 40.0, 9.0 / 40.0
_DP_A41, _DP_A42, _DP_A43 = 44.0 / 45.0, -56.0 / 15.0, 32.0 / 9.0
_DP_A51, _DP_A52, _DP_A53, _DP_A54 = 19372.0 / 6561.0, -25360.0 / 2187.0, 64448.0 / 6561.0, -212.0 / 729.0
_DP_A61, _DP_A62, _DP_A63, _DP_A64, _DP_A65 = (
    9017.0 / 3168.0, -355.0 / 33.0, 46732.0 / 5247.0, 49.0 / 176.0, -5103.0 / 18656.0
)
_DP_B1, _DP_B3, _DP_B4, _DP_B5, _DP_B6 = (
    35.0 / 384.0, 500.0 / 1113.0, 125.0 / 192.0, -2187.0 / 6784.0, 11.0 / 84.0
)
# Difference b5 - b4 for 4th-order embedded error estimation (e2 == 0)
_DP_E1 = 71.0 / 57600.0
_DP_E3 = -71.0 / 16695.0
_DP_E4 = 71.0 / 1920.0
_DP_E5 = -17253.0 / 339200.0
_DP_E6 = 22.0 / 525.0
_DP_E7 = -1.0 / 40.0

State7D = tuple[float, float, float, float, float, float, float]
CancelCheck = Callable[[], bool] | None


def _rk45_try_step(
    state: State7D,
    k1: State7D,
    dt: float,
    config: SimulationConfig,
) -> tuple[State7D, State7D, tuple[float, float, float, float]]:
    """
    Perform one Dormand-Prince RK45 step of size dt.
    Returns (5th_order_state, k7_fsal, error_estimate_4d).
    """
    x, y, vx, vy, wd, wb, wm = state

    k2 = _ode_rhs(
        y + dt * _DP_A21 * k1[1],
        vx + dt * _DP_A21 * k1[2],
        vy + dt * _DP_A21 * k1[3],
        config,
    )
    k3 = _ode_rhs(
        y + dt * (_DP_A31 * k1[1] + _DP_A32 * k2[1]),
        vx + dt * (_DP_A31 * k1[2] + _DP_A32 * k2[2]),
        vy + dt * (_DP_A31 * k1[3] + _DP_A32 * k2[3]),
        config,
    )
    k4 = _ode_rhs(
        y + dt * (_DP_A41 * k1[1] + _DP_A42 * k2[1] + _DP_A43 * k3[1]),
        vx + dt * (_DP_A41 * k1[2] + _DP_A42 * k2[2] + _DP_A43 * k3[2]),
        vy + dt * (_DP_A41 * k1[3] + _DP_A42 * k2[3] + _DP_A43 * k3[3]),
        config,
    )
    k5 = _ode_rhs(
        y + dt * (_DP_A51 * k1[1] + _DP_A52 * k2[1] + _DP_A53 * k3[1] + _DP_A54 * k4[1]),
        vx + dt * (_DP_A51 * k1[2] + _DP_A52 * k2[2] + _DP_A53 * k3[2] + _DP_A54 * k4[2]),
        vy + dt * (_DP_A51 * k1[3] + _DP_A52 * k2[3] + _DP_A53 * k3[3] + _DP_A54 * k4[3]),
        config,
    )
    k6 = _ode_rhs(
        y + dt * (_DP_A61 * k1[1] + _DP_A62 * k2[1] + _DP_A63 * k3[1] + _DP_A64 * k4[1] + _DP_A65 * k5[1]),
        vx + dt * (_DP_A61 * k1[2] + _DP_A62 * k2[2] + _DP_A63 * k3[2] + _DP_A64 * k4[2] + _DP_A65 * k5[2]),
        vy + dt * (_DP_A61 * k1[3] + _DP_A62 * k2[3] + _DP_A63 * k3[3] + _DP_A64 * k4[3] + _DP_A65 * k5[3]),
        config,
    )

    nx = x + dt * (_DP_B1 * k1[0] + _DP_B3 * k3[0] + _DP_B4 * k4[0] + _DP_B5 * k5[0] + _DP_B6 * k6[0])
    ny = y + dt * (_DP_B1 * k1[1] + _DP_B3 * k3[1] + _DP_B4 * k4[1] + _DP_B5 * k5[1] + _DP_B6 * k6[1])
    nvx = vx + dt * (_DP_B1 * k1[2] + _DP_B3 * k3[2] + _DP_B4 * k4[2] + _DP_B5 * k5[2] + _DP_B6 * k6[2])
    nvy = vy + dt * (_DP_B1 * k1[3] + _DP_B3 * k3[3] + _DP_B4 * k4[3] + _DP_B5 * k5[3] + _DP_B6 * k6[3])
    nwd = wd + dt * (_DP_B1 * k1[4] + _DP_B3 * k3[4] + _DP_B4 * k4[4] + _DP_B5 * k5[4] + _DP_B6 * k6[4])
    nwb = wb + dt * (_DP_B1 * k1[5] + _DP_B3 * k3[5] + _DP_B4 * k4[5] + _DP_B5 * k5[5] + _DP_B6 * k6[5])
    nwm = wm + dt * (_DP_B1 * k1[6] + _DP_B3 * k3[6] + _DP_B4 * k4[6] + _DP_B5 * k5[6] + _DP_B6 * k6[6])

    y5: State7D = (nx, ny, nvx, nvy, nwd, nwb, nwm)
    k7 = _ode_rhs(ny, nvx, nvy, config)

    err4 = (
        dt * (_DP_E1 * k1[0] + _DP_E3 * k3[0] + _DP_E4 * k4[0] + _DP_E5 * k5[0] + _DP_E6 * k6[0] + _DP_E7 * k7[0]),
        dt * (_DP_E1 * k1[1] + _DP_E3 * k3[1] + _DP_E4 * k4[1] + _DP_E5 * k5[1] + _DP_E6 * k6[1] + _DP_E7 * k7[1]),
        dt * (_DP_E1 * k1[2] + _DP_E3 * k3[2] + _DP_E4 * k4[2] + _DP_E5 * k5[2] + _DP_E6 * k6[2] + _DP_E7 * k7[2]),
        dt * (_DP_E1 * k1[3] + _DP_E3 * k3[3] + _DP_E4 * k4[3] + _DP_E5 * k5[3] + _DP_E6 * k6[3] + _DP_E7 * k7[3]),
    )
    return y5, k7, err4


def _rk45_advance(state: State7D, dt: float, config: SimulationConfig) -> State7D:
    """Advance state by dt using the 5th-order Dormand-Prince formula."""
    k1 = _ode_rhs(state[1], state[2], state[3], config)
    y5, _, _ = _rk45_try_step(state, k1, dt, config)
    return y5


def _locate_ground_impact(
    state_cur: State7D,
    dt: float,
    config: SimulationConfig,
    advance_fn: Callable[[State7D, float, SimulationConfig], State7D],
    iterations: int = 44,
) -> tuple[float, State7D]:
    """Localize y(tau) == 0 on [0, dt] via bisection using the active step integrator."""
    lo, hi = 0.0, dt
    for _ in range(iterations):
        mid = 0.5 * (lo + hi)
        mid_state = advance_fn(state_cur, mid, config)
        if mid_state[1] > 0.0:
            lo = mid
        else:
            hi = mid
    hit_dt = 0.5 * (lo + hi)
    return hit_dt, advance_fn(state_cur, hit_dt, config)


def _locate_apex(
    state_cur: State7D,
    dt: float,
    config: SimulationConfig,
    advance_fn: Callable[[State7D, float, SimulationConfig], State7D],
    iterations: int = 32,
) -> tuple[float, float]:
    """Localize vy(tau) == 0 on [0, dt] via bisection when vertical velocity crosses zero."""
    lo, hi = 0.0, dt
    for _ in range(iterations):
        mid = 0.5 * (lo + hi)
        mid_state = advance_fn(state_cur, mid, config)
        if mid_state[3] > 0.0:
            lo = mid
        else:
            hi = mid
    apex_dt = 0.5 * (lo + hi)
    apex_state = advance_fn(state_cur, apex_dt, config)
    return apex_dt, apex_state[1]


def _finalize_numerical_result(
    config: SimulationConfig,
    solver_used: str,
    steps_taken: int,
    rejected_steps: int,
    times: list[float],
    xs: list[float],
    ys: list[float],
    vxs: list[float],
    vys: list[float],
    axs: list[float],
    ays: list[float],
    drag_works: list[float],
    buoy_works: list[float],
    magnus_works: list[float],
    max_height: float,
    time_to_apex: float,
    max_speed: float,
) -> SimulationResult:
    """Assemble a verified SimulationResult after confirmed ground impact."""
    flight_time = times[-1]
    range_x = xs[-1]
    impact_speed = math.hypot(vxs[-1], vys[-1])
    impact_angle_deg = math.degrees(math.atan2(vys[-1], vxs[-1]))

    ke0 = 0.5 * config.mass * config.speed ** 2
    pe0 = potential_energy(config.launch_height, config)
    kef = 0.5 * config.mass * impact_speed ** 2
    pef = potential_energy(0.0, config)

    return SimulationResult(
        config=config,
        status=TerminationStatus.IMPACT,
        status_message="Ground impact detected",
        solver_used=solver_used,
        steps_taken=steps_taken,
        rejected_steps=rejected_steps,
        times=times,
        xs=xs,
        ys=ys,
        vxs=vxs,
        vys=vys,
        axs=axs,
        ays=ays,
        drag_works=drag_works,
        buoyancy_works=buoy_works,
        magnus_works=magnus_works,
        flight_time=flight_time,
        range_x=range_x,
        max_height=max_height,
        time_to_apex=time_to_apex,
        impact_speed=impact_speed,
        impact_angle_deg=impact_angle_deg,
        max_speed=max_speed,
        initial_kinetic_energy=ke0,
        final_kinetic_energy=kef,
        initial_potential_energy=pe0,
        final_potential_energy=pef,
        initial_mechanical_energy=ke0 + pe0,
        final_mechanical_energy=kef + pef,
        drag_work=drag_works[-1],
        buoyancy_work=buoy_works[-1],
        magnus_work=magnus_works[-1],
    )


def solve_numerical(
    config: SimulationConfig,
    max_steps: int | None = None,
    cancel_check: CancelCheck = None,
) -> SimulationResult:
    """
    Solve 2D projectile motion using fixed-step RK4 integration with bisection
    ground-impact localization and explicit failure checks.
    """
    error = validate_config(config)
    if error is not None:
        raise InvalidConfigError(error)

    step_limit = config.max_steps if max_steps is None else max_steps
    if step_limit < 1:
        raise InvalidConfigError("Maximum integration steps must be a positive integer.")

    rad = math.radians(config.angle_deg)
    vx = 0.0 if abs(abs(config.angle_deg) - 90.0) <= 1e-12 else config.speed * math.cos(rad)
    vy = config.speed * math.sin(rad)
    x, y, t = 0.0, config.launch_height, 0.0
    wd, wb, wm = 0.0, 0.0, 0.0

    est_t = (vy + math.sqrt(max(0.0, vy * vy + 2.0 * config.gravity * y))) / config.gravity
    if config.fixed_step > 0.0:
        dt = config.fixed_step
    else:
        dt = max(1e-5, min(0.01, est_t / 1500.0))
        if y == 0.0 and vy > 0.0:
            dt = min(dt, max(1e-6, 0.25 * (vy / config.gravity)))

    ax, ay = compute_acceleration(y, vx, vy, config)
    times = [t]
    xs, ys = [x], [y]
    vxs, vys = [vx], [vy]
    axs, ays = [ax], [ay]
    drag_works, buoy_works, magnus_works = [wd], [wb], [wm]

    max_height = y
    time_to_apex = 0.0
    max_speed = math.hypot(vx, vy)
    landed = False
    steps_taken = 0

    for step in range(1, step_limit + 1):
        if cancel_check is not None and (step & 63 == 0) and cancel_check():
            raise IntegrationError(TerminationStatus.CANCELLED, "Simulation cancelled.", steps_taken=steps_taken)

        steps_taken = step
        state_cur: State7D = (x, y, vx, vy, wd, wb, wm)
        state_next = _rk4_step(state_cur, dt, config)
        _check_numerical_health(state_next, steps_taken)

        nx, ny, nvx, nvy, nwd, nwb, nwm = state_next
        nt = t + dt

        if nt > config.max_sim_time:
            raise IntegrationError(
                TerminationStatus.NO_GROUND_IMPACT,
                f"Projectile did not intersect ground within max_sim_time ({config.max_sim_time:g} s).",
                steps_taken=steps_taken,
            )

        if vy > 0.0 and nvy <= 0.0:
            apex_dt, apex_y = _locate_apex(state_cur, dt, config, _rk4_step)
            if apex_y > max_height:
                max_height = apex_y
                time_to_apex = t + apex_dt

        if ny <= 0.0 and (y > 0.0 or (vy > 0.0 and nt > 0.0)):
            hit_dt, final_state = _locate_ground_impact(state_cur, dt, config, _rk4_step)
            fx, _, fvx, fvy, fwd, fwb, fwm = final_state
            ft = t + hit_dt
            fax, fay = compute_acceleration(0.0, fvx, fvy, config)
            _check_numerical_health((fx, 0.0, fvx, fvy, fwd, fwb, fwm, fax, fay), steps_taken)

            times.append(ft)
            xs.append(fx)
            ys.append(0.0)
            vxs.append(fvx)
            vys.append(fvy)
            axs.append(fax)
            ays.append(fay)
            drag_works.append(fwd)
            buoy_works.append(fwb)
            magnus_works.append(fwm)
            max_speed = max(max_speed, math.hypot(fvx, fvy))
            landed = True
            break

        if ny > max_height:
            max_height = ny
            time_to_apex = nt

        x, y, vx, vy, wd, wb, wm, t = nx, ny, nvx, nvy, nwd, nwb, nwm, nt
        ax, ay = compute_acceleration(y, vx, vy, config)
        _check_numerical_health((x, y, vx, vy, ax, ay), steps_taken)

        max_speed = max(max_speed, math.hypot(vx, vy))
        times.append(t)
        xs.append(x)
        ys.append(y)
        vxs.append(vx)
        vys.append(vy)
        axs.append(ax)
        ays.append(ay)
        drag_works.append(wd)
        buoy_works.append(wb)
        magnus_works.append(wm)

    if not landed:
        raise IntegrationError(
            TerminationStatus.MAX_STEPS_REACHED,
            f"Maximum integration steps ({step_limit}) reached before ground impact.",
            steps_taken=steps_taken,
        )

    return _finalize_numerical_result(
        config, "rk4", steps_taken, 0,
        times, xs, ys, vxs, vys, axs, ays,
        drag_works, buoy_works, magnus_works,
        max_height, time_to_apex, max_speed,
    )


def solve_rk45(
    config: SimulationConfig,
    max_steps: int | None = None,
    cancel_check: CancelCheck = None,
) -> SimulationResult:
    """
    Solve 2D projectile motion using adaptive Dormand-Prince RK45 (5th-order
    propagation with 4th-order embedded error control and FSAL reuse).

    Default tolerances (rtol=1e-7, atol=1e-9) keep local position and velocity
    truncation errors sub-millimeter even across long multi-kilometer arcs while
    remaining safely above IEEE-754 float64 rounding noise.
    """
    error = validate_config(config)
    if error is not None:
        raise InvalidConfigError(error)

    step_limit = config.max_steps if max_steps is None else max_steps
    if step_limit < 1:
        raise InvalidConfigError("Maximum integration steps must be a positive integer.")

    rad = math.radians(config.angle_deg)
    vx = 0.0 if abs(abs(config.angle_deg) - 90.0) <= 1e-12 else config.speed * math.cos(rad)
    vy = config.speed * math.sin(rad)
    x, y, t = 0.0, config.launch_height, 0.0
    wd, wb, wm = 0.0, 0.0, 0.0

    est_t = (vy + math.sqrt(max(0.0, vy * vy + 2.0 * config.gravity * y))) / config.gravity
    dt = min(config.max_step, max(config.min_step, est_t / 200.0))
    if y == 0.0 and vy > 0.0:
        dt = min(dt, max(config.min_step, 0.25 * (vy / config.gravity)))

    k1 = _ode_rhs(y, vx, vy, config)
    ax, ay = k1[2], k1[3]
    times = [t]
    xs, ys = [x], [y]
    vxs, vys = [vx], [vy]
    axs, ays = [ax], [ay]
    drag_works, buoy_works, magnus_works = [wd], [wb], [wm]

    max_height = y
    time_to_apex = 0.0
    max_speed = math.hypot(vx, vy)
    landed = False
    accepted_steps = 0
    rejected_steps = 0
    total_attempts = 0
    max_total_attempts = step_limit * 10

    while accepted_steps < step_limit and total_attempts < max_total_attempts:
        total_attempts += 1
        if cancel_check is not None and (total_attempts & 63 == 0) and cancel_check():
            raise IntegrationError(TerminationStatus.CANCELLED, "Simulation cancelled.", steps_taken=accepted_steps)

        state_cur: State7D = (x, y, vx, vy, wd, wb, wm)
        state_next, k7, err4 = _rk45_try_step(state_cur, k1, dt, config)

        try:
            _check_numerical_health(state_next, accepted_steps + 1)
        except IntegrationError:
            # If a trial step blew up because dt was too large, shrink step before failing
            if dt > config.min_step * 2.0:
                rejected_steps += 1
                dt = max(config.min_step, dt * 0.25)
                continue
            raise

        # Weighted RMS error norm across physical state (x, y, vx, vy)
        err_sq_sum = 0.0
        for i in range(4):
            scale = config.atol + config.rtol * max(abs(state_cur[i]), abs(state_next[i]))
            ratio = err4[i] / scale
            err_sq_sum += ratio * ratio
        err_norm = math.sqrt(0.25 * err_sq_sum)

        if not math.isfinite(err_norm):
            raise IntegrationError(
                TerminationStatus.INVALID_NUMERICAL_STATE,
                "Adaptive error norm became non-finite.",
                steps_taken=accepted_steps,
            )

        if err_norm > 1.0:
            rejected_steps += 1
            if dt <= config.min_step * (1.0 + 1e-12):
                raise IntegrationError(
                    TerminationStatus.TOLERANCE_NOT_MET,
                    f"Requested tolerances (rtol={config.rtol:g}, atol={config.atol:g}) "
                    f"could not be met at minimum step size ({config.min_step:g} s).",
                    steps_taken=accepted_steps,
                )
            shrink = max(0.2, 0.9 * (err_norm ** -0.25))
            dt = max(config.min_step, dt * shrink)
            continue

        # Step accepted
        accepted_steps += 1
        nx, ny, nvx, nvy, nwd, nwb, nwm = state_next
        nt = t + dt

        if nt > config.max_sim_time:
            raise IntegrationError(
                TerminationStatus.NO_GROUND_IMPACT,
                f"Projectile did not intersect ground within max_sim_time ({config.max_sim_time:g} s).",
                steps_taken=accepted_steps,
            )

        if vy > 0.0 and nvy <= 0.0:
            apex_dt, apex_y = _locate_apex(state_cur, dt, config, _rk45_advance)
            if apex_y > max_height:
                max_height = apex_y
                time_to_apex = t + apex_dt

        if ny <= 0.0 and (y > 0.0 or (vy > 0.0 and nt > 0.0)):
            hit_dt, final_state = _locate_ground_impact(state_cur, dt, config, _rk45_advance)
            fx, _, fvx, fvy, fwd, fwb, fwm = final_state
            ft = t + hit_dt
            fax, fay = compute_acceleration(0.0, fvx, fvy, config)
            _check_numerical_health((fx, 0.0, fvx, fvy, fwd, fwb, fwm, fax, fay), accepted_steps)

            times.append(ft)
            xs.append(fx)
            ys.append(0.0)
            vxs.append(fvx)
            vys.append(fvy)
            axs.append(fax)
            ays.append(fay)
            drag_works.append(fwd)
            buoy_works.append(fwb)
            magnus_works.append(fwm)
            max_speed = max(max_speed, math.hypot(fvx, fvy))
            landed = True
            break

        if ny > max_height:
            max_height = ny
            time_to_apex = nt

        x, y, vx, vy, wd, wb, wm, t = nx, ny, nvx, nvy, nwd, nwb, nwm, nt
        k1 = k7  # FSAL reuse
        ax, ay = k1[2], k1[3]
        _check_numerical_health((x, y, vx, vy, ax, ay), accepted_steps)

        max_speed = max(max_speed, math.hypot(vx, vy))
        times.append(t)
        xs.append(x)
        ys.append(y)
        vxs.append(vx)
        vys.append(vy)
        axs.append(ax)
        ays.append(ay)
        drag_works.append(wd)
        buoy_works.append(wb)
        magnus_works.append(wm)

        # Compute next adaptive step size
        growth = 5.0 if err_norm <= 1e-16 else min(5.0, max(0.2, 0.9 * (err_norm ** -0.2)))
        dt = min(config.max_step, max(config.min_step, dt * growth))

    if not landed:
        raise IntegrationError(
            TerminationStatus.MAX_STEPS_REACHED,
            f"Maximum integration steps ({step_limit}) reached before ground impact.",
            steps_taken=accepted_steps,
        )

    return _finalize_numerical_result(
        config, "rk45", accepted_steps, rejected_steps,
        times, xs, ys, vxs, vys, axs, ays,
        drag_works, buoy_works, magnus_works,
        max_height, time_to_apex, max_speed,
    )


def run_simulation(config: SimulationConfig, cancel_check: CancelCheck = None) -> SimulationResult:
    """Run either the exact analytical solver, adaptive RK45, or fixed-step RK4."""
    error = validate_config(config)
    if error is not None:
        raise InvalidConfigError(error)

    if config.solver == SolverMethod.RK4:
        return solve_numerical(config, cancel_check=cancel_check)
    if config.solver == SolverMethod.RK45:
        return solve_rk45(config, cancel_check=cancel_check)

    # AUTO mode: exact analytical solution for ideal uniform-gravity vacuum
    if not config.air_resistance and not config.altitude_gravity:
        return solve_analytical(config)
    return solve_rk45(config, cancel_check=cancel_check)
