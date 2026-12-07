"""
U.S. Standard Atmosphere 1976 (0–86 km geometric altitude) and planetary constants.

Implements the seven piecewise-linear temperature layers of the U.S. Standard
Atmosphere (1976) in geopotential altitude H = (R0 * z) / (R0 + z) up to the
mesopause ceiling (H = 84,852 m, geometric z ≈ 86,000 m), along with Sutherland's
dynamic viscosity law.

Limitations:
- Intended as a stationary, idealized terrestrial reference atmosphere.
- Above 86,000 m geometric altitude, continuum ISA 1976 breaks down and air
  density is set to 0.0 kg/m^3 rather than extrapolating unvalidated formulas.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


# Fundamental constants (U.S. Standard Atmosphere, 1976 / SI)
STANDARD_GRAVITY: float = 9.80665        # m/s^2
EARTH_RADIUS: float = 6_371_000.0        # m (mean Earth radius for gravity)
ISA_EARTH_RADIUS: float = 6_356_766.0    # m (ISA 1976 geopotential reference radius)
SEA_LEVEL_PRESSURE: float = 101_325.0    # Pa
SEA_LEVEL_TEMP: float = 288.15           # K (15 °C)
SEA_LEVEL_DENSITY: float = 1.225         # kg/m^3 (approx. P0*M/(R*T0) = 1.2250)
GAS_CONSTANT: float = 8.31432            # J/(mol·K) (exact ISA 1976 value)
MOLAR_MASS_AIR: float = 0.0289644        # kg/mol
SPECIFIC_GAS_AIR: float = GAS_CONSTANT / MOLAR_MASS_AIR  # ~287.053 J/(kg·K)
AIR_GAMMA: float = 1.4                   # Heat capacity ratio for diatomic ideal air
SUTHERLAND_BETA: float = 1.458e-6        # kg/(m·s·K^0.5)
SUTHERLAND_S: float = 110.4              # K
ISA_MAX_GEOMETRIC_ALT_M: float = 86_000.0
ISA_MAX_GEOPOTENTIAL_ALT_M: float = 84_852.0


@dataclass(frozen=True)
class AtmosphereLayer:
    """Base parameters for one layer of the U.S. Standard Atmosphere 1976."""

    base_geopotential_m: float
    base_temp_k: float
    lapse_rate_k_per_m: float
    base_pressure_pa: float


@dataclass(frozen=True)
class AtmosphereState:
    """Atmospheric state at geometric altitude z (m)."""

    geometric_altitude_m: float
    geopotential_altitude_m: float
    temperature_k: float
    pressure_pa: float
    density_kg_m3: float
    dynamic_viscosity_pa_s: float
    speed_of_sound_m_s: float
    within_isa_domain: bool


@dataclass(frozen=True)
class PlanetPreset:
    """Surface gravity (m/s^2) and mean planetary radius (m)."""

    name: str
    gravity: float
    radius: float


PLANET_PRESETS: dict[str, PlanetPreset] = {
    "Earth (9.80665 m/s²)": PlanetPreset("Earth", gravity=9.80665, radius=6_371_000.0),
    "Moon (1.62000 m/s²)": PlanetPreset("Moon", gravity=1.62, radius=1_737_400.0),
    "Mars (3.72076 m/s²)": PlanetPreset("Mars", gravity=3.72076, radius=3_389_500.0),
    "Jupiter (24.7900 m/s²)": PlanetPreset("Jupiter", gravity=24.79, radius=69_911_000.0),
}

PLANET_GRAVITY: dict[str, float] = {k: v.gravity for k, v in PLANET_PRESETS.items()}


def _build_isa_1976_layers() -> tuple[AtmosphereLayer, ...]:
    """Precompute exact continuous base pressures across the 7 ISA 1976 layers."""
    spec = (
        (0.0, 288.15, -0.0065),
        (11_000.0, 216.65, 0.0),
        (20_000.0, 216.65, 0.0010),
        (32_000.0, 228.65, 0.0028),
        (47_000.0, 270.65, 0.0),
        (51_000.0, 270.65, -0.0028),
        (71_000.0, 214.65, -0.0020),
    )
    layers: list[AtmosphereLayer] = []
    p_cur = SEA_LEVEL_PRESSURE

    for idx, (h_b, t_b, lapse) in enumerate(spec):
        layers.append(AtmosphereLayer(h_b, t_b, lapse, p_cur))
        if idx + 1 < len(spec):
            dh = spec[idx + 1][0] - h_b
            if lapse == 0.0:
                p_cur = p_cur * math.exp(-(STANDARD_GRAVITY * MOLAR_MASS_AIR * dh) / (GAS_CONSTANT * t_b))
            else:
                t_next = t_b + lapse * dh
                exponent = (STANDARD_GRAVITY * MOLAR_MASS_AIR) / (GAS_CONSTANT * lapse)
                p_cur = p_cur * (t_b / t_next) ** exponent

    return tuple(layers)


ISA_1976_LAYERS: tuple[AtmosphereLayer, ...] = _build_isa_1976_layers()


def geometric_to_geopotential(z_m: float) -> float:
    """Convert geometric altitude z (m) to geopotential altitude H (m)."""
    z = max(0.0, z_m)
    return (ISA_EARTH_RADIUS * z) / (ISA_EARTH_RADIUS + z)


def sutherland_viscosity(temp_k: float) -> float:
    """Compute dynamic viscosity of air (Pa·s) via Sutherland's law."""
    t = max(1.0, temp_k)
    return (SUTHERLAND_BETA * (t ** 1.5)) / (t + SUTHERLAND_S)


def isa_atmosphere_state(altitude_m: float) -> AtmosphereState:
    """
    Evaluate the U.S. Standard Atmosphere 1976 at geometric altitude z (m).

    Valid for 0 <= z <= 86,000 m. Below 0 m clamps to sea-level conditions;
    above 86,000 m returns zero continuum density (outside ISA 1976 domain).
    """
    z = max(0.0, float(altitude_m))
    if z > ISA_MAX_GEOMETRIC_ALT_M:
        # Outside continuum ISA 1976 range (> 86 km): density is treated as 0.0
        h_cap = ISA_MAX_GEOPOTENTIAL_ALT_M
        t_cap = 186.946  # ISA temperature near 84.852 km geopotential
        return AtmosphereState(
            geometric_altitude_m=z,
            geopotential_altitude_m=geometric_to_geopotential(z),
            temperature_k=t_cap,
            pressure_pa=0.0,
            density_kg_m3=0.0,
            dynamic_viscosity_pa_s=sutherland_viscosity(t_cap),
            speed_of_sound_m_s=math.sqrt(AIR_GAMMA * SPECIFIC_GAS_AIR * t_cap),
            within_isa_domain=False,
        )

    h = min(geometric_to_geopotential(z), ISA_MAX_GEOPOTENTIAL_ALT_M)

    layer = ISA_1976_LAYERS[0]
    for candidate in ISA_1976_LAYERS:
        if h >= candidate.base_geopotential_m:
            layer = candidate
        else:
            break

    dh = h - layer.base_geopotential_m
    temp = layer.base_temp_k + layer.lapse_rate_k_per_m * dh
    if layer.lapse_rate_k_per_m == 0.0:
        pressure = layer.base_pressure_pa * math.exp(
            -(STANDARD_GRAVITY * MOLAR_MASS_AIR * dh) / (GAS_CONSTANT * layer.base_temp_k)
        )
    else:
        exponent = (STANDARD_GRAVITY * MOLAR_MASS_AIR) / (GAS_CONSTANT * layer.lapse_rate_k_per_m)
        pressure = layer.base_pressure_pa * (layer.base_temp_k / temp) ** exponent

    density = (pressure * MOLAR_MASS_AIR) / (GAS_CONSTANT * temp)
    viscosity = sutherland_viscosity(temp)
    sound_speed = math.sqrt(AIR_GAMMA * SPECIFIC_GAS_AIR * temp)

    return AtmosphereState(
        geometric_altitude_m=z,
        geopotential_altitude_m=h,
        temperature_k=temp,
        pressure_pa=pressure,
        density_kg_m3=density,
        dynamic_viscosity_pa_s=viscosity,
        speed_of_sound_m_s=sound_speed,
        within_isa_domain=True,
    )
