<div align="center">
  <img src="assets/icon.png" alt="Projectile Motion Studio Icon" width="110" />
  <h1>Projectile Motion Studio</h1>
  <p>
    A physically accurate, interactive <strong>2D Projectile Motion Simulator</strong> powered by
    <strong>PySide6</strong>, <strong>PyQtGraph</strong>, and a <strong>4th-Order Runge-Kutta (RK4)</strong> physics engine.
  </p>
</div>

---

## Downloads

<!-- DOWNLOAD_TABLE_START -->
**Release `v1.0.2`** — Choose the build matching your operating system, CPU architecture, and package type:

| Operating System | Architecture | Type | Download |
| --- | --- | --- | --- |
| Windows | x64 (AMD64) | Installer (`.exe`) | [ProjectileMotionStudio-windows-x64-setup.exe](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-windows-x64-setup.exe) |
| Windows | x64 (AMD64) | Portable (`.exe`) | [ProjectileMotionStudio-windows-x64-portable.exe](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-windows-x64-portable.exe) |
| Windows | ARM64 | Installer (`.exe`) | [ProjectileMotionStudio-windows-arm64-setup.exe](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-windows-arm64-setup.exe) |
| Windows | ARM64 | Portable (`.exe`) | [ProjectileMotionStudio-windows-arm64-portable.exe](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-windows-arm64-portable.exe) |
| Linux (Debian / Ubuntu / Mint) | x64 (`amd64`) | Installer (`.deb`) | [ProjectileMotionStudio-linux-amd64.deb](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-linux-amd64.deb) |
| Linux (Debian / Ubuntu / Mint) | ARM64 (`arm64`) | Installer (`.deb`) | [ProjectileMotionStudio-linux-arm64.deb](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-linux-arm64.deb) |
| Linux (Fedora / RHEL / openSUSE) | x64 (`x86_64`) | Installer (`.rpm`) | [ProjectileMotionStudio-linux-amd64.rpm](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-linux-amd64.rpm) |
| Linux (Fedora / RHEL / openSUSE) | ARM64 (`aarch64`) | Installer (`.rpm`) | [ProjectileMotionStudio-linux-arm64.rpm](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-linux-arm64.rpm) |
| Linux (Arch / Manjaro) | x64 (`x86_64`) | Installer (`.pkg.tar.zst`) | [ProjectileMotionStudio-linux-amd64.pkg.tar.zst](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-linux-amd64.pkg.tar.zst) |
| Linux (Arch / Manjaro) | ARM64 (`aarch64`) | Installer (`.pkg.tar.zst`) | [ProjectileMotionStudio-linux-arm64.pkg.tar.zst](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-linux-arm64.pkg.tar.zst) |
| Linux (Universal) | x64 (`amd64`) | Portable (`.tar.gz`) | [ProjectileMotionStudio-linux-amd64-portable.tar.gz](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-linux-amd64-portable.tar.gz) |
| Linux (Universal) | ARM64 (`arm64`) | Portable (`.tar.gz`) | [ProjectileMotionStudio-linux-arm64-portable.tar.gz](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-linux-arm64-portable.tar.gz) |
| macOS | Apple Silicon (`arm64`) | Installer (`.dmg`) | [ProjectileMotionStudio-macos-arm64.dmg](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-macos-arm64.dmg) |
| macOS | Apple Silicon (`arm64`) | Portable (`.zip`) | [ProjectileMotionStudio-macos-arm64-portable.zip](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-macos-arm64-portable.zip) |
| macOS | Intel (`x64`) | Installer (`.dmg`) | [ProjectileMotionStudio-macos-x64.dmg](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-macos-x64.dmg) |
| macOS | Intel (`x64`) | Portable (`.zip`) | [ProjectileMotionStudio-macos-x64-portable.zip](https://github.com/alim0820/projectile-motion-simulator/releases/download/v1.0.2/ProjectileMotionStudio-macos-x64-portable.zip) |
<!-- DOWNLOAD_TABLE_END -->

> **Note:** This table is automatically updated on every release by GitHub Actions.

---

## Features

- **High-Precision Numerical Physics (RK4):** 4th-order Runge-Kutta integration with bisection root-finding for exact ground impact ($y = 0$) and cubic Hermite interpolation for smooth timeline scrubbing.
- **Vacuum Reference Overlay:** Compare realistic trajectories against the ideal analytical parabola in real time.
- **Real-World Projectile & Planet Presets:** Baseball, Golf Ball, Soccer Ball, Cannonball, Artillery Shell, Ping Pong Ball, plus Earth, Moon, Mars, and Jupiter gravity.
- **Interactive Telemetry & Controls:** Real-time cards for position, velocity, acceleration, air density $\rho(y)$, and mechanical energy $E$, normalized force vectors, `1:1` aspect ratio lock, per-field & global reset, rich `?` tooltips, and **CSV export**.

---

## Running from Source (Without Compiling)

Make sure you have **Python 3.11+** installed:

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

### Keyboard Shortcuts
- `Space` — Play / Pause simulation
- `R` — Reset to $t = 0$

### Running Unit Tests

```bash
python -m unittest discover -s tests -v
```

---

## Building Locally with Nuitka (`--onefile`)

Install build dependencies (`nuitka`, `ordered-set`, `zstandard`):

```bash
python -m pip install -r requirements-dev.txt
```

- **Windows (PowerShell):**
  ```powershell
  ./scripts/build_windows.ps1
  ```
  Produces `dist/ProjectileMotionStudio-windows-<arch>-portable.exe` and (if Inno Setup 6 is installed) `dist/ProjectileMotionStudio-windows-<arch>-setup.exe`.

- **Linux (Bash):**
  ```bash
  chmod +x scripts/build_linux.sh
  ./scripts/build_linux.sh
  ```
  Produces `.tar.gz` (portable) plus `.deb`, `.rpm`, and `.pkg.tar.zst` (if `dpkg-deb` and `fpm` are installed).

- **macOS (Bash):**
  ```bash
  chmod +x scripts/build_macos.sh
  ./scripts/build_macos.sh
  ```
  Produces `ProjectileMotionStudio-macos-<arch>-portable.zip` and `ProjectileMotionStudio-macos-<arch>.dmg`.

---

## Contributing & Pull Requests

Contributions, bug reports, and feature ideas are warmly welcome!
If you'd like to improve the physics model, UI/UX, or packaging:

1. **Fork** the repository.
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Make your changes and ensure unit tests pass: `python -m unittest discover -s tests -v`
4. Commit your changes and push to your fork.
5. Open a **Pull Request** describing what you changed and why!

---

## Physics Concepts & Mathematical Model

This simulator models a spherical projectile of mass $m$, diameter $d$, cross-sectional area $A = \pi (d/2)^2$, and volume $V = \frac{4}{3}\pi (d/2)^3$ under the combined action of gravity, buoyancy, aerodynamic drag, wind, and Magnus spin:

$$\vec{a} = \vec{g}(y) + \frac{\rho(y) V}{m}\bigl(-\vec{g}(y)\bigr) - \frac{1}{2m}\rho(y) C_d A |\vec{v}_{\text{rel}}|\,\vec{v}_{\text{rel}} + \frac{1}{2m}\rho(y) C_L A |\vec{v}_{\text{rel}}|\,(\hat{\omega} \times \vec{v}_{\text{rel}})$$

### 1. International Standard Atmosphere (ISA)
Air density $\rho(y)$ varies with altitude $y$:
- **Troposphere ($0 \le y \le 11{,}000\text{ m}$):**
  $$T(y) = T_0 - L y, \qquad P(y) = P_0 \left(\frac{T(y)}{T_0}\right)^{\frac{g_0 M}{R L}}, \qquad \rho(y) = \frac{P(y) M}{R T(y)}$$
  with $T_0 = 288.15\text{ K}$, $L = 0.0065\text{ K/m}$, $P_0 = 101{,}325\text{ Pa}$, $M = 0.0289644\text{ kg/mol}$.
- **Lower Stratosphere ($11{,}000 < y \le 20{,}000\text{ m}$):** Isothermal at $T_{11} = 216.65\text{ K}$ with exponential density decay.

### 2. Quadratic Aerodynamic Drag & Wind
Relative velocity with respect to the moving air mass is $\vec{v}_{\text{rel}} = (v_x - w_x, \; v_y - w_y)$. The drag force always opposes $\vec{v}_{\text{rel}}$ and scales with $|\vec{v}_{\text{rel}}|^2$:
$$\vec{F}_d = -\frac{1}{2}\rho(y) C_d A |\vec{v}_{\text{rel}}|\,\vec{v}_{\text{rel}}$$

### 3. Magnus Effect (Spin-Induced Lift)
A spinning projectile ($\omega$ in rad/s around the $z$-axis) deflects air and experiences a force perpendicular to $\vec{v}_{\text{rel}}$:
$$\vec{F}_M = \frac{1}{2}\rho(y) C_L A |\vec{v}_{\text{rel}}|\,(-v_{\text{rel},y}, \; v_{\text{rel},x}), \qquad C_L = \min\left(0.6, \; 1.5\frac{|\omega| r}{|\vec{v}_{\text{rel}}|}\right)$$
Backspin ($\omega > 0$) generates upward lift; topspin ($\omega < 0$) drives the projectile downward.

### 4. Archimedes Buoyancy & Inverse-Square Gravity
- **Buoyancy:** $\vec{F}_b = \rho(y) V g(y)\,\hat{y}$, opposing gravity.
- **Altitude-Dependent Gravity:** Optionally models Newton's inverse-square law $g(y) = g_0 \left(\frac{R}{R + y}\right)^2$, with corresponding gravitational potential energy $U(y) = m g_0 \frac{R y}{R + y}$.

### 5. Mechanical Energy & Drag Dissipation
At every instant, kinetic energy $K = \frac{1}{2}m(v_x^2 + v_y^2)$, potential energy $U(y)$, and total mechanical energy $E = K + U$ are tracked, reporting total energy lost $\Delta E_{\text{drag}} = E_0 - E_{\text{impact}}$.

---

## Author

- GitHub: [@alim0820](https://github.com/alim0820)
