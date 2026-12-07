<div align="center">
  <img src="assets/icon.png" alt="Projectile Motion Studio Icon" width="110" />
  <h1>Projectile Motion Studio</h1>
  <p>
    A scientifically transparent, interactive <strong>2D Projectile Motion Simulator</strong> built with
    <strong>PySide6</strong>, <strong>PyQtGraph</strong>, and an adaptive <strong>Dormand–Prince RK45</strong> physics engine.
  </p>

  <p>
    <a href="https://github.com/alim0820/projectile-motion-simulator/releases/latest">
      <img src="https://img.shields.io/github/v/release/alim0820/projectile-motion-simulator?style=for-the-badge&logo=github&color=2563EB" alt="Latest Release" />
    </a>
    <a href="https://github.com/alim0820/projectile-motion-simulator/actions/workflows/release.yml">
      <img src="https://img.shields.io/github/actions/workflow/status/alim0820/projectile-motion-simulator/release.yml?branch=master&style=for-the-badge&logo=githubactions&logoColor=white&label=Build" alt="Build Status" />
    </a>
    <a href="https://github.com/alim0820/projectile-motion-simulator/releases">
      <img src="https://img.shields.io/github/downloads/alim0820/projectile-motion-simulator/total?style=for-the-badge&color=059669" alt="Total Downloads" />
    </a>
    <a href="https://github.com/alim0820/projectile-motion-simulator/blob/master/LICENSE">
      <img src="https://img.shields.io/github/license/alim0820/projectile-motion-simulator?style=for-the-badge&color=F59E0B" alt="License" />
    </a>
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  </p>
</div>

---

## Downloads & Supported Platforms

<!-- DOWNLOAD_TABLE_START -->
**Latest Release** — Pick your OS and CPU architecture:

| Platform | Architecture | Installer | Portable |
| --- | --- | --- | --- |
| ![Windows](https://img.shields.io/badge/Windows-0078D6?style=flat-square&logo=windows&logoColor=white) | `x64` (AMD64) | [![Installer_.exe](https://img.shields.io/badge/Installer_.exe-2563EB?style=flat-square&logo=windows&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-windows-x64-setup.exe) | [![Portable_.exe](https://img.shields.io/badge/Portable_.exe-059669?style=flat-square)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-windows-x64-portable.exe) |
| ![Windows](https://img.shields.io/badge/Windows-0078D6?style=flat-square&logo=windows&logoColor=white) | `ARM64` | [![Installer_.exe](https://img.shields.io/badge/Installer_.exe-2563EB?style=flat-square&logo=windows&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-windows-arm64-setup.exe) | [![Portable_.exe](https://img.shields.io/badge/Portable_.exe-059669?style=flat-square)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-windows-arm64-portable.exe) |
| ![Ubuntu / Debian](https://img.shields.io/badge/Ubuntu_%2F_Debian-E95420?style=flat-square&logo=ubuntu&logoColor=white) | `x64` (amd64) | [![Package_.deb](https://img.shields.io/badge/Package_.deb-D70A53?style=flat-square&logo=debian&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-amd64.deb) | [![Portable_.tar.gz](https://img.shields.io/badge/Portable_.tar.gz-059669?style=flat-square&logo=linux&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-amd64-portable.tar.gz) |
| ![Ubuntu / Debian](https://img.shields.io/badge/Ubuntu_%2F_Debian-E95420?style=flat-square&logo=ubuntu&logoColor=white) | `ARM64` (arm64) | [![Package_.deb](https://img.shields.io/badge/Package_.deb-D70A53?style=flat-square&logo=debian&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-arm64.deb) | [![Portable_.tar.gz](https://img.shields.io/badge/Portable_.tar.gz-059669?style=flat-square&logo=linux&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-arm64-portable.tar.gz) |
| ![Fedora / RHEL](https://img.shields.io/badge/Fedora_%2F_RHEL-51A2DA?style=flat-square&logo=fedora&logoColor=white) | `x64` (x86_64) | [![Package_.rpm](https://img.shields.io/badge/Package_.rpm-294172?style=flat-square&logo=redhat&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-amd64.rpm) | [![Portable_.tar.gz](https://img.shields.io/badge/Portable_.tar.gz-059669?style=flat-square&logo=linux&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-amd64-portable.tar.gz) |
| ![Fedora / RHEL](https://img.shields.io/badge/Fedora_%2F_RHEL-51A2DA?style=flat-square&logo=fedora&logoColor=white) | `ARM64` (aarch64) | [![Package_.rpm](https://img.shields.io/badge/Package_.rpm-294172?style=flat-square&logo=redhat&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-arm64.rpm) | [![Portable_.tar.gz](https://img.shields.io/badge/Portable_.tar.gz-059669?style=flat-square&logo=linux&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-arm64-portable.tar.gz) |
| ![Arch / Manjaro](https://img.shields.io/badge/Arch_%2F_Manjaro-1793D1?style=flat-square&logo=archlinux&logoColor=white) | `x64` (x86_64) | [![Package_.pkg.tar.zst](https://img.shields.io/badge/Package_.pkg.tar.zst-1793D1?style=flat-square&logo=archlinux&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-amd64.pkg.tar.zst) | [![Portable_.tar.gz](https://img.shields.io/badge/Portable_.tar.gz-059669?style=flat-square&logo=linux&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-amd64-portable.tar.gz) |
| ![Arch / Manjaro](https://img.shields.io/badge/Arch_%2F_Manjaro-1793D1?style=flat-square&logo=archlinux&logoColor=white) | `ARM64` (aarch64) | [![Package_.pkg.tar.zst](https://img.shields.io/badge/Package_.pkg.tar.zst-1793D1?style=flat-square&logo=archlinux&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-arm64.pkg.tar.zst) | [![Portable_.tar.gz](https://img.shields.io/badge/Portable_.tar.gz-059669?style=flat-square&logo=linux&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-linux-arm64-portable.tar.gz) |
| ![macOS](https://img.shields.io/badge/macOS-000000?style=flat-square&logo=apple&logoColor=white) | `Apple Silicon` (arm64) | [![Installer_.dmg](https://img.shields.io/badge/Installer_.dmg-2563EB?style=flat-square&logo=apple&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-macos-arm64.dmg) | [![Portable_.zip](https://img.shields.io/badge/Portable_.zip-059669?style=flat-square)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-macos-arm64-portable.zip) |
| ![macOS](https://img.shields.io/badge/macOS-000000?style=flat-square&logo=apple&logoColor=white) | `Intel` (x64) | [![Installer_.dmg](https://img.shields.io/badge/Installer_.dmg-2563EB?style=flat-square&logo=apple&logoColor=white)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-macos-x64.dmg) | [![Portable_.zip](https://img.shields.io/badge/Portable_.zip-059669?style=flat-square)](https://github.com/alim0820/projectile-motion-simulator/releases/latest/download/ProjectileMotionStudio-macos-x64-portable.zip) |
<!-- DOWNLOAD_TABLE_END -->

> **Note:** The release pipeline requires all Windows, Linux, and macOS builds to pass unit tests and `--self-check` verification before publishing, and dynamically builds this table strictly from verified release assets.

---

## Features Overview

- **Numerical Integration (`RK45` & `RK4`):** Adaptive 5th-order Dormand–Prince (`RK45`) with 4th-order embedded error control, fixed-step `RK4` reference solver, and exact analytical kinematics for uniform-gravity vacuum runs.
- **Explicit Failure & State Handling:** Distinguishes `READY`, `RUNNING`, `SIMULATING`, `COMPLETED`, `FAILED`, `CANCELLED`, and `PARAMS CHANGED`. Never displays stale curves or bogus endpoints if an integration fails to intersect ground, diverges, or hits step limits.
- **Responsive Multi-Threaded UI:** Runs numerical integration in a `QThread` worker with cancellation support and race-condition guards.
- **Multi-Tab Scientific Plots:**
  - **Trajectory ($y$ vs $x$):** Predicted path, vacuum reference, pinned comparison overlay, apex & impact markers, `1:1` aspect lock, and directionally accurate normalized vectors.
  - **Kinematics vs Time:** $x(t), y(t), v_x(t), v_y(t), \lvert \vec{v}(t) \rvert$ synchronized with the playback timeline.
  - **Energy & Work:** Tracks $K(t), U(t), E_{\mathrm{mech}}(t)$, and ground-frame drag work $W_{\mathrm{drag}}(t)$.
  - **Atmosphere (ISA 1976):** Plots $\rho(z)$ across the 0–86 km standard atmosphere alongside peak projectile altitude.
  - **Compare & Sweep:** Side-by-side comparison table (`Active` vs `Pinned` vs `Vacuum`) and multi-run parameter sweep explorer.
- **Reproducible Experiments:** Versioned JSON save/load (`schema_version: 1` with strict validation) and metadata-rich CSV export with SI units and energy accounting.

---

## Installation & Running from Source

Requires **Python 3.11+**:

```bash
git clone https://github.com/alim0820/projectile-motion-simulator.git
cd projectile-motion-simulator
python -m venv .venv

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

python -m pip install -r requirements.txt
python main.py
```

Headless CLI verification flags:

```bash
python main.py --version
python main.py --self-check
```

---

## Usage Guide & Keyboard Shortcuts

1. Pick a **Projectile Preset** (*Custom*, *Baseball*, *Golf Ball*, *Soccer Ball*, *Cannonball*, *Artillery Shell*, *Ping Pong Ball*) or customize initial conditions, body geometry, planetary body, and aerodynamic options.
2. Hover or click any **`?`** badge to view physical definitions, units, and behavioral notes; use per-field **`↺`** or **`Reset All`** to restore defaults.
3. Choose the **Integration Method** (`Auto`, `Adaptive RK45`, `Fixed-Step RK4`) and **Accuracy Tolerance**, then click **`Apply & Simulate`** (or **`Cancel`** if running a long trajectory).
4. Use **`Play`**, **`Step 0.05 s`**, **`Reset`**, or scrub the **Timeline** (driven by $C^2$-continuous quintic Hermite interpolation).
5. Click **`Pin Run`** to overlay a baseline trajectory for comparison, **`Save JSON` / `Load JSON`** to persist configurations, or **`Export Trajectory (CSV)`** to save full time-series and metadata.

### Keyboard Shortcuts
- `Space` — Play / Pause animation
- `R` — Reset playback timeline to $t = 0$

---

## Units & Parameters

All internal calculations strictly use **SI units**:

| Quantity | Symbol | Unit | Valid Domain |
| --- | --- | --- | --- |
| Initial speed | $v_0$ | `m/s` | $> 0$ |
| Launch angle | $\theta$ | `deg` (`°`) | $[-90^\circ, 90^\circ]$ ($> 0^\circ$ if $y_0 = 0$) |
| Position / Altitude | $x, y, y_0$ | `m` | $y_0 \ge 0$ |
| Velocity / Wind | $v_x, v_y, w_x, w_y$ | `m/s` | finite |
| Acceleration / Gravity | $a_x, a_y, g_0$ | `m/s²` | $g_0 > 0$ |
| Planetary radius | $R$ | `m` | $> 0$ |
| Mass | $m$ | `kg` | $> 0$ |
| Diameter | $d$ | `m` | $> 0$ |
| Drag coefficient | $C_d$ | dimensionless | $\ge 0$ |
| Spin rate | $\omega$ | `RPM` (converted to `rad/s`) | finite |
| Air density | $\rho$ | `kg/m³` | $\ge 0$ |
| Force | $F$ | `N` | — |
| Energy / Work | $K, U, E, W$ | `J` | — |
| Time | $t$ | `s` | $\ge 0$ |

---

## Physics Models & Mathematical Formulations

For a spherical projectile of mass $m$, diameter $d$, cross-sectional area $A = \pi (d/2)^2$, and volume $V = \frac{4}{3}\pi (d/2)^3$, the equations of motion in the ground frame are:

$$\vec{a} = \vec{g}(y) - \frac{\rho(y) V}{m}\vec{g}(y) - \frac{1}{2m}\rho(y) C_d A \lvert\vec{v}_{\mathrm{rel}}\rvert \vec{v}_{\mathrm{rel}} + \frac{1}{2m}\rho(y) C_L A \lvert\vec{v}_{\mathrm{rel}}\rvert (\hat{z} \times \vec{v}_{\mathrm{rel}})$$

### 1. Ideal Projectile Motion (Vacuum Reference)
When aerodynamics and altitude-varying gravity are disabled, the closed-form analytical solution is evaluated directly for $y_0 \ge 0$ and $v_{y0} = v_0 \sin\theta$:

$$t_{\mathrm{flight}} = \frac{v_{y0} + \sqrt{v_{y0}^2 + 2 g_0 y_0}}{g_0}, \qquad x(t) = v_{x0} t, \qquad y(t) = y_0 + v_{y0} t - \frac{1}{2}g_0 t^2$$

### 2. U.S. Standard Atmosphere 1976 (ISA 1976)
When enabled, air density $\rho(z)$ is computed across all **7 layers** of the U.S. Standard Atmosphere (1976) from geometric altitude $z = 0\text{ m}$ up to $z = 86{,}000\text{ m}$ (geopotential $H = \frac{R_0 z}{R_0 + z} \le 84{,}852\text{ m}$, $R_0 = 6{,}356{,}766\text{ m}$):

$$T(H) = T_b + L_b (H - H_b), \qquad \rho(H) = \frac{P(H) M}{R^* T(H)}$$

Pressure follows the hydrostatic barometric equation within each lapse-rate or isothermal layer, and dynamic viscosity $\mu(T)$ follows Sutherland's law. Above $86{,}000\text{ m}$, continuum ISA density is set to $0\text{ kg/m}^3$ instead of extrapolating outside the standard's domain.

### 3. Aerodynamic Drag & 2D Wind
Relative velocity with respect to the surrounding air is $\vec{v}_{\mathrm{rel}} = (v_x - w_x, v_y - w_y)$:

$$\vec{F}_{\mathrm{drag}} = -\frac{1}{2}\rho(y) C_d A \lvert\vec{v}_{\mathrm{rel}}\rvert \vec{v}_{\mathrm{rel}}$$

Two drag coefficient modes are available:
- **Constant $C_d$:** Fixed user-supplied coefficient.
- **Morrison (2013) Smooth Sphere $C_d(\mathrm{Re})$:** Reynolds-number correlation using $\mathrm{Re} = \frac{\rho(y)\lvert\vec{v}_{\mathrm{rel}}\rvert d}{\mu(T(y))}$ for incompressible smooth spheres up to $\mathrm{Re} = 10^6$ (clamped safely outside $[10^{-6}, 10^6]$).

### 4. Magnus Effect (Simplified Spin Model)
For spin $\omega$ (positive = counter-clockwise / backspin), the lift force acts along $\hat{z} \times \vec{v}_{\mathrm{rel}} = (-v_{\mathrm{rel},y}, v_{\mathrm{rel},x})$:

$$\vec{F}_M = \operatorname{sgn}(\omega)\frac{1}{2}\rho(y) C_L(S) A \lvert\vec{v}_{\mathrm{rel}}\rvert (-v_{\mathrm{rel},y}, v_{\mathrm{rel},x}), \qquad C_L(S) = \frac{S}{2S + 1}, \quad S = \frac{\lvert\omega\rvert r}{\lvert\vec{v}_{\mathrm{rel}}\rvert}$$

This smooth $C^\infty$ saturation model approaches $C_L \to 0.5$ at high spin while avoiding non-differentiable corners during adaptive step-size control.

### 5. Archimedes Buoyancy & Altitude-Dependent Gravity
- **Buoyancy:** $\vec{F}_{\mathrm{buoy}} = \rho(y) V g(y)\,\hat{y}$, opposing gravity in proportion to displaced air mass.
- **Planetary Gravity:** Each planetary preset (*Earth*, *Moon*, *Mars*, *Jupiter*) sets both surface gravity $g_0$ and mean planetary radius $R$. When inverse-square gravity is enabled:

$$g(y) = g_0 \left(\frac{R}{R + y}\right)^2, \qquad U(y) = m g_0 \frac{R y}{R + y}$$

### 6. Ground-Frame Energy & Work Accounting
Mechanical energy $E = K + U$ is **not** conserved when aerodynamic forces or wind act, and $\Delta E_{\mathrm{mech}} = E_f - E_0$ does not equal drag dissipation alone whenever buoyancy, wind, or wind-coupled Magnus forces do work. The solver integrates ground-frame power directly along the trajectory:

$$P_i(t) = \vec{F}_i(t) \cdot \vec{v}_{\mathrm{ground}}(t), \qquad \Delta E_{\mathrm{mech}} = W_{\mathrm{drag}} + W_{\mathrm{buoyancy}} + W_{\mathrm{Magnus}}$$

In still air ($\vec{w} = \vec{0}$), $W_{\mathrm{drag}} \le 0$ represents energy dissipated by drag and $W_{\mathrm{Magnus}} = 0$. In a strong tailwind, drag can transfer positive energy ($W_{\mathrm{drag}} > 0$) to the projectile.

---

## Numerical Methods

- **Adaptive Dormand–Prince (`RK45`):** 5th-order Runge–Kutta propagation with an embedded 4th-order error estimator and FSAL reuse. Default tolerances (`rtol = 1e-7`, `atol = 1e-9`) balance sub-millimeter global accuracy across multi-kilometer trajectories against IEEE-754 float64 precision while taking orders of magnitude fewer steps than fine fixed-step grids.
- **Fixed-Step `RK4` Reference:** Preserved as an explicit solver option for verification and comparison.
- **Ground-Impact & Apex Event Localization:** When a step crosses $y = 0$ (or $v_y = 0$ at the apex), bisection root-finding over the active integrator step localizes the exact crossing rather than snapping to the first post-ground sample.
- **Quintic Hermite Interpolation:** `SimulationResult.state_at(t)` evaluates a $C^2$-continuous quintic Hermite polynomial on $(p, v, a)$ and computes velocity and acceleration as its exact first and second analytical derivatives, with linear fallback on ultra-short intervals ($\Delta t \le 10^{-8}\text{ s}$) to prevent floating-point instability.

---

## Model Assumptions & Limitations

- **Spherical Point-Mass Dynamics:** Models 2D translational motion of a rigid sphere; 3D lateral deflection, yaw/pitch attitude dynamics, and spin-rate decay are not modeled.
- **Constant $C_d$ & Smooth-Sphere Approximations:** Constant $C_d$ ignores Reynolds and Mach regimes. The Morrison (2013) option applies to smooth spheres in incompressible subsonic flow ($\mathrm{Re} \le 10^6$) and does not model transonic/supersonic wave drag or surface dimple drag-crisis shifts (e.g., golf balls).
- **Simplified Magnus Model:** The rational saturation formula $C_L = S/(2S+1)$ captures qualitative lift direction and saturation but is not a substitute for wind-tunnel data or CFD boundary-layer simulation.
- **Idealized Atmosphere & Flat Non-Rotating Earth:** U.S. Standard Atmosphere 1976 assumes dry, static terrestrial air up to 86 km (zero density above 86 km) and does not account for humidity, weather fronts, Earth curvature on ground impact ($y = 0$), or Coriolis/centrifugal forces.
- **Planetary Presets:** Planetary presets vary $g_0$ and $R$; enabling air resistance on non-Earth bodies uses the configured air density model unless air resistance is toggled off.

---

## Testing & Benchmarks

Run the full unit and invariant test suite:

```bash
python -m unittest discover -s tests -v
```

Run the independent solver performance benchmark:

```bash
python -m benchmarks.benchmark_solvers
```

---

## Building Standalone Executables (Nuitka `--onefile`)

Install build dependencies (`nuitka`, `ordered-set`, `zstandard`):

```bash
python -m pip install -r requirements-dev.txt
```

- **Windows (PowerShell):**
  ```powershell
  ./scripts/build_windows.ps1
  ```
  Builds `ProjectileMotionStudio-windows-<arch>-portable.exe`, runs `--self-check`, and (if Inno Setup 6 is installed) builds `ProjectileMotionStudio-windows-<arch>-setup.exe`.

- **Linux (Bash):**
  ```bash
  chmod +x scripts/build_linux.sh
  ./scripts/build_linux.sh
  ```
  Builds the Nuitka binary, runs `--self-check`, packages `.tar.gz` (portable), and generates `.deb`, `.rpm`, and `.pkg.tar.zst` (when `dpkg-deb` and `fpm` are available).

- **macOS (Bash):**
  ```bash
  chmod +x scripts/build_macos.sh
  ./scripts/build_macos.sh
  ```
  Builds `ProjectileMotionStudio.app`, runs `--self-check`, and packages `.zip` (portable) and `.dmg`.

---

## Project Structure

```text
projectile-motion-simulator/
├── .github/workflows/
│   └── release.yml         # Cross-platform test, Nuitka build, self-check & release pipeline
├── assets/
│   ├── icon.png            # Application icon (1254x1254)
│   └── icon.ico            # Windows multi-platform icon (256x256)
├── benchmarks/
│   └── benchmark_solvers.py
├── installer/
│   ├── linux/projectile-motion-studio.desktop
│   └── windows/setup.iss
├── scripts/
│   ├── build_linux.sh
│   ├── build_macos.sh
│   ├── build_windows.ps1
│   └── update_readme_downloads.py
├── src/
│   ├── __init__.py
│   ├── atmosphere.py       # 7-layer U.S. Standard Atmosphere 1976 & planetary presets
│   ├── io_utils.py         # Versioned JSON config, rich CSV export & parameter sweep
│   ├── main_window.py      # Primary PySide6 GUI window
│   ├── physics.py          # Analytical, adaptive RK45, RK4 solvers & quintic Hermite state
│   ├── styles.py           # Cross-platform dark QSS theme
│   ├── version.py          # Centralized app version metadata
│   ├── widgets.py          # Input controls, telemetry cards & analytical plots
│   └── worker.py           # QThread worker with cancellation support
├── tests/
│   ├── test_io.py          # JSON schema, CSV export, sweep & release table tests
│   ├── test_models.py      # ISA 1976, drag, Magnus, buoyancy, planets & invariant tests
│   └── test_physics.py     # Solvers, convergence, energy accounting, interpolation & errors
├── main.py                 # Application entry point (--version, --self-check)
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## Contributing & License

Licensed under the [MIT License](LICENSE). Contributions, physics validations, and Pull Requests are welcome:

1. Fork the repository and create a branch (`git checkout -b feature/your-change`).
2. Add or update unit tests and verify `python -m unittest discover -s tests -v` passes.
3. Open a Pull Request describing the scientific or engineering rationale for your change.

- Author: [@alim0820](https://github.com/alim0820)
