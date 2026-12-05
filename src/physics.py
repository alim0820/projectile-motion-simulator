"""
Realistic 2D Projectile Motion Physics Engine.

Implements:
- Analytical kinematics for ideal (vacuum, uniform gravity) motion
- 4th-order Runge-Kutta (RK4) numerical integration for realistic motion
- International Standard Atmosphere (ISA) altitude-dependent air density
- Newton's inverse-square altitude-dependent gravity
- Quadratic aerodynamic drag with 2D wind vector
- Magnus lift/swerve force from projectile spin
- Archimedes buoyancy force
- Mechanical energy tracking (kinetic, gravitational potential, dissipated)
"""

from __future__ import annotations

import bisect
import math
from dataclasses import dataclass, field


# Physical constants (SI units)
STANDARD_GRAVITY: float = 9.80665        # m/s^2
EARTH_RADIUS: float = 6_371_000.0        # m
SEA_LEVEL_PRESSURE: float = 101_325.0    # Pa
SEA_LEVEL_TEMP: float = 288.15           # K (15 °C)
SEA_LEVEL_DENSITY: float = 1.225         # kg/m^3
LAPSE_RATE: float = 0.0065               # K/m (troposphere)
GAS_CONSTANT: float = 8.314462618        # J/(mol·K)
MOLAR_MASS_AIR: float = 0.0289644        # kg/mol
TROPOPAUSE_ALT: float = 11_000.0         # m
STRATOSPHERE_ALT: float = 20_000.0       # m
TROPOPAUSE_TEMP: float = SEA_LEVEL_TEMP - LAPSE_RATE * TROPOPAUSE_ALT  # 216.65 K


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


PLANET_GRAVITY: dict[str, float] = {
    "Earth (9.80665 m/s²)": 9.80665,
    "Moon (1.62000 m/s²)": 1.62,
    "Mars (3.72076 m/s²)": 3.72076,
    "Jupiter (24.7900 m/s²)": 24.79,
}


@dataclass(frozen=True)
class SimulationConfig:
    """Complete physical configuration for a 2D projectile simulation."""

    speed: float = 30.0
    angle_deg: float = 45.0
    launch_height: float = 0.0
    gravity: float = STANDARD_GRAVITY
    mass: float = 1.0
    diameter: float = 0.10
    drag_coeff: float = 0.47
    air_resistance: bool = True
    isa_atmosphere: bool = True
    altitude_gravity: bool = False
    buoyancy: bool = True
    wind_x: float = 0.0
    wind_y: float = 0.0
    spin_rpm: float = 0.0
    planet_radius: float = EARTH_RADIUS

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


@dataclass
class SimulationResult:
    """Full trajectory data and summary metrics from a simulation run."""

    config: SimulationConfig
    times: list[float] = field(default_factory=list)
    xs: list[float] = field(default_factory=list)
    ys: list[float] = field(default_factory=list)
    vxs: list[float] = field(default_factory=list)
    vys: list[float] = field(default_factory=list)
    axs: list[float] = field(default_factory=list)
    ays: list[float] = field(default_factory=list)
    flight_time: float = 0.0
    range_x: float = 0.0
    max_height: float = 0.0
    time_to_apex: float = 0.0
    impact_speed: float = 0.0
    impact_angle_deg: float = 0.0
    initial_energy: float = 0.0
    final_energy: float = 0.0

    @property
    def energy_lost(self) -> float:
        return self.initial_energy - self.final_energy

    def state_at(self, t: float) -> SimulationState:
        """Interpolate the physical state at any time t in [0, flight_time]."""
        if not self.times:
            raise ValueError("SimulationResult contains no trajectory samples.")

        t = min(max(float(t), 0.0), self.flight_time)
        idx = bisect.bisect_right(self.times, t) - 1
        idx = max(0, min(idx, len(self.times) - 2))

        t0 = self.times[idx]
        t1 = self.times[idx + 1]
        dt = t1 - t0
        u = (t - t0) / dt if dt > 1e-12 else 0.0

        # Cubic Hermite interpolation for position using velocities
        u2 = u * u
        u3 = u2 * u
        h00 = 2.0 * u3 - 3.0 * u2 + 1.0
        h10 = u3 - 2.0 * u2 + u
        h01 = -2.0 * u3 + 3.0 * u2
        h11 = u3 - u2

        x = h00 * self.xs[idx] + h10 * dt * self.vxs[idx] + h01 * self.xs[idx + 1] + h11 * dt * self.vxs[idx + 1]
        y = max(0.0, h00 * self.ys[idx] + h10 * dt * self.vys[idx] + h01 * self.ys[idx + 1] + h11 * dt * self.vys[idx + 1])

        vx = self.vxs[idx] + u * (self.vxs[idx + 1] - self.vxs[idx])
        vy = self.vys[idx] + u * (self.vys[idx + 1] - self.vys[idx])
        ax = self.axs[idx] + u * (self.axs[idx + 1] - self.axs[idx])
        ay = self.ays[idx] + u * (self.ays[idx + 1] - self.ays[idx])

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
        )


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
    Compute air density (kg/m^3) at altitude y (m) using the
    International Standard Atmosphere (ISA) model.
    """
    if not config.air_resistance:
        return 0.0
    if not config.isa_atmosphere:
        return SEA_LEVEL_DENSITY

    h = max(0.0, y)
    exponent = (STANDARD_GRAVITY * MOLAR_MASS_AIR) / (GAS_CONSTANT * LAPSE_RATE)

    if h <= TROPOPAUSE_ALT:
        temp = SEA_LEVEL_TEMP - LAPSE_RATE * h
        pressure = SEA_LEVEL_PRESSURE * (temp / SEA_LEVEL_TEMP) ** exponent
        return (pressure * MOLAR_MASS_AIR) / (GAS_CONSTANT * temp)

    # Density at tropopause (11 km)
    p11 = SEA_LEVEL_PRESSURE * (TROPOPAUSE_TEMP / SEA_LEVEL_TEMP) ** exponent
    rho11 = (p11 * MOLAR_MASS_AIR) / (GAS_CONSTANT * TROPOPAUSE_TEMP)

    if h <= STRATOSPHERE_ALT:
        return rho11 * math.exp(-(STANDARD_GRAVITY * MOLAR_MASS_AIR * (h - TROPOPAUSE_ALT)) / (GAS_CONSTANT * TROPOPAUSE_TEMP))

    # Above 20 km: smooth exponential continuation
    rho20 = rho11 * math.exp(-(STANDARD_GRAVITY * MOLAR_MASS_AIR * (STRATOSPHERE_ALT - TROPOPAUSE_ALT)) / (GAS_CONSTANT * TROPOPAUSE_TEMP))
    return rho20 * math.exp(-(h - STRATOSPHERE_ALT) / 6340.0)


def compute_acceleration(y: float, vx: float, vy: float, config: SimulationConfig) -> tuple[float, float]:
    """Compute total acceleration (ax, ay) from gravity, drag, Magnus lift, and buoyancy."""
    g = local_gravity(y, config)
    ax = 0.0
    ay = -g

    if not config.air_resistance:
        return ax, ay

    rho = air_density(y, config)
    if rho <= 0.0:
        return ax, ay

    # Buoyancy (Archimedes' principle)
    if config.buoyancy:
        ay += (rho * config.volume * g) / config.mass

    # Relative velocity with respect to air
    v_rx = vx - config.wind_x
    v_ry = vy - config.wind_y
    v_rel = math.hypot(v_rx, v_ry)

    if v_rel > 1e-12:
        # Quadratic aerodynamic drag: F_d = -0.5 * rho * Cd * A * |v_rel| * v_rel
        drag_factor = 0.5 * rho * config.drag_coeff * config.area * v_rel / config.mass
        ax -= drag_factor * v_rx
        ay -= drag_factor * v_ry

        # Magnus effect from spin around z-axis: F_M = 0.5 * rho * Cl * A * |v_rel| * (-v_ry, v_rx)
        omega = config.spin_rad_s
        if abs(omega) > 1e-12:
            spin_param = abs(omega) * config.radius / v_rel
            cl = min(0.6, 1.5 * spin_param)
            sign = 1.0 if omega > 0.0 else -1.0
            magnus_factor = sign * 0.5 * rho * cl * config.area * v_rel / config.mass
            ax += magnus_factor * (-v_ry)
            ay += magnus_factor * v_rx

    return ax, ay


def validate_config(config: SimulationConfig) -> str | None:
    """Return an error message if the configuration cannot produce a valid trajectory."""
    if config.speed <= 0.0 or not math.isfinite(config.speed):
        return "Initial speed must be positive."
    if config.gravity <= 0.0 or not math.isfinite(config.gravity):
        return "Gravity must be positive."
    if config.mass <= 0.0 or not math.isfinite(config.mass):
        return "Mass must be positive."
    if config.diameter <= 0.0 or not math.isfinite(config.diameter):
        return "Diameter must be positive."
    if config.launch_height < 0.0 or not math.isfinite(config.launch_height):
        return "Launch height cannot be negative."
    vy0 = config.speed * math.sin(math.radians(config.angle_deg))
    if config.launch_height == 0.0 and vy0 <= 1e-9:
        return "Launch angle must be > 0° when launching from ground level (y₀ = 0)."
    return None


def solve_analytical(config: SimulationConfig, num_samples: int = 500) -> SimulationResult:
    """Exact analytical solution for ideal 2D projectile motion (no air resistance, uniform g)."""
    rad = math.radians(config.angle_deg)
    vx0 = config.speed * math.cos(rad)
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

    for i in range(num_samples):
        t = flight_time * i / (num_samples - 1)
        x = vx0 * t
        y = max(0.0, y0 + vy0 * t - 0.5 * g * t * t)
        vy = vy0 - g * t
        times.append(t)
        xs.append(x)
        ys.append(y)
        vxs.append(vx0)
        vys.append(vy)
        axs.append(0.0)
        ays.append(-g)

    vy_impact = vy0 - g * flight_time
    impact_speed = math.hypot(vx0, vy_impact)
    impact_angle_deg = math.degrees(math.atan2(vy_impact, vx0))
    e0 = 0.5 * config.mass * config.speed ** 2 + potential_energy(y0, config)
    ef = 0.5 * config.mass * impact_speed ** 2

    return SimulationResult(
        config=config,
        times=times,
        xs=xs,
        ys=ys,
        vxs=vxs,
        vys=vys,
        axs=axs,
        ays=ays,
        flight_time=flight_time,
        range_x=range_x,
        max_height=max_height,
        time_to_apex=time_to_apex,
        impact_speed=impact_speed,
        impact_angle_deg=impact_angle_deg,
        initial_energy=e0,
        final_energy=ef,
    )


def _rk4_step(
    x: float,
    y: float,
    vx: float,
    vy: float,
    dt: float,
    config: SimulationConfig,
) -> tuple[float, float, float, float]:
    """Advance state (x, y, vx, vy) by dt using 4th-order Runge-Kutta."""
    ax1, ay1 = compute_acceleration(y, vx, vy, config)
    k1_x, k1_y, k1_vx, k1_vy = vx, vy, ax1, ay1

    y2 = y + 0.5 * dt * k1_y
    vx2 = vx + 0.5 * dt * k1_vx
    vy2 = vy + 0.5 * dt * k1_vy
    ax2, ay2 = compute_acceleration(y2, vx2, vy2, config)
    k2_x, k2_y, k2_vx, k2_vy = vx2, vy2, ax2, ay2

    y3 = y + 0.5 * dt * k2_y
    vx3 = vx + 0.5 * dt * k2_vx
    vy3 = vy + 0.5 * dt * k2_vy
    ax3, ay3 = compute_acceleration(y3, vx3, vy3, config)
    k3_x, k3_y, k3_vx, k3_vy = vx3, vy3, ax3, ay3

    y4 = y + dt * k3_y
    vx4 = vx + dt * k3_vx
    vy4 = vy + dt * k3_vy
    ax4, ay4 = compute_acceleration(y4, vx4, vy4, config)
    k4_x, k4_y, k4_vx, k4_vy = vx4, vy4, ax4, ay4

    nx = x + (dt / 6.0) * (k1_x + 2.0 * k2_x + 2.0 * k3_x + k4_x)
    ny = y + (dt / 6.0) * (k1_y + 2.0 * k2_y + 2.0 * k3_y + k4_y)
    nvx = vx + (dt / 6.0) * (k1_vx + 2.0 * k2_vx + 2.0 * k3_vx + k4_vx)
    nvy = vy + (dt / 6.0) * (k1_vy + 2.0 * k2_vy + 2.0 * k3_vy + k4_vy)
    return nx, ny, nvx, nvy


def solve_numerical(config: SimulationConfig, max_steps: int = 250_000) -> SimulationResult:
    """
    Solve 2D projectile motion using RK4 integration with bisection root-finding
    for exact ground impact (y = 0).
    """
    rad = math.radians(config.angle_deg)
    vx = config.speed * math.cos(rad)
    vy = config.speed * math.sin(rad)
    x = 0.0
    y = config.launch_height
    t = 0.0

    # Estimate vacuum flight time to pick an appropriate, accurate time step
    est_t = (vy + math.sqrt(max(0.0, vy * vy + 2.0 * config.gravity * y))) / config.gravity
    dt = max(0.0005, min(0.01, est_t / 1500.0))

    ax, ay = compute_acceleration(y, vx, vy, config)
    times = [t]
    xs = [x]
    ys = [y]
    vxs = [vx]
    vys = [vy]
    axs = [ax]
    ays = [ay]

    max_height = y
    time_to_apex = 0.0

    for _ in range(max_steps):
        nx, ny, nvx, nvy = _rk4_step(x, y, vx, vy, dt, config)
        nt = t + dt

        # Check for apex (vertical velocity crosses from positive to non-positive)
        if vy > 0.0 and nvy <= 0.0:
            frac = vy / (vy - nvy) if (vy - nvy) > 1e-12 else 0.0
            _, apex_y, _, _ = _rk4_step(x, y, vx, vy, frac * dt, config)
            if apex_y > max_height:
                max_height = apex_y
                time_to_apex = t + frac * dt

        # Check for ground impact
        if ny <= 0.0 and nt > 0.0:
            # Bisection on [0, dt] to pinpoint y == 0
            lo, hi = 0.0, dt
            for _ in range(28):
                mid = 0.5 * (lo + hi)
                _, my, _, _ = _rk4_step(x, y, vx, vy, mid, config)
                if my > 0.0:
                    lo = mid
                else:
                    hi = mid
            hit_dt = 0.5 * (lo + hi)
            fx, _, fvx, fvy = _rk4_step(x, y, vx, vy, hit_dt, config)
            ft = t + hit_dt
            fax, fay = compute_acceleration(0.0, fvx, fvy, config)

            times.append(ft)
            xs.append(fx)
            ys.append(0.0)
            vxs.append(fvx)
            vys.append(fvy)
            axs.append(fax)
            ays.append(fay)
            break

        if ny > max_height:
            max_height = ny
            time_to_apex = nt

        x, y, vx, vy, t = nx, ny, nvx, nvy, nt
        ax, ay = compute_acceleration(y, vx, vy, config)
        times.append(t)
        xs.append(x)
        ys.append(y)
        vxs.append(vx)
        vys.append(vy)
        axs.append(ax)
        ays.append(ay)

    flight_time = times[-1]
    range_x = xs[-1]
    impact_speed = math.hypot(vxs[-1], vys[-1])
    impact_angle_deg = math.degrees(math.atan2(vys[-1], vxs[-1]))
    e0 = 0.5 * config.mass * config.speed ** 2 + potential_energy(config.launch_height, config)
    ef = 0.5 * config.mass * impact_speed ** 2

    return SimulationResult(
        config=config,
        times=times,
        xs=xs,
        ys=ys,
        vxs=vxs,
        vys=vys,
        axs=axs,
        ays=ays,
        flight_time=flight_time,
        range_x=range_x,
        max_height=max_height,
        time_to_apex=time_to_apex,
        impact_speed=impact_speed,
        impact_angle_deg=impact_angle_deg,
        initial_energy=e0,
        final_energy=ef,
    )


def run_simulation(config: SimulationConfig) -> SimulationResult:
    """Run either the exact analytical solver or the RK4 numerical solver."""
    error = validate_config(config)
    if error is not None:
        raise ValueError(error)

    if not config.air_resistance and not config.altitude_gravity:
        return solve_analytical(config)
    return solve_numerical(config)
