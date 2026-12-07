"""Main application window for the Projectile Motion Simulator."""

from __future__ import annotations

import csv
import math
from dataclasses import replace

from PySide6.QtCore import QElapsedTimer, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from src.physics import (
    PLANET_GRAVITY,
    PRESETS,
    STANDARD_GRAVITY,
    SimulationConfig,
    SimulationResult,
    run_simulation,
    validate_config,
)
from src.styles import DARK_STYLESHEET
from src.widgets import (
    CheckOptionField,
    LabeledComboField,
    MetricCard,
    NoWheelComboBox,
    ParameterField,
    TrajectoryPlotWidget,
)


class MainWindow(QMainWindow):
    """Primary GUI window coordinating physical parameters, playback, and telemetry."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Projectile Motion Studio — Realistic Physics Engine")
        self.resize(1480, 930)
        self.setMinimumSize(1160, 760)

        self.result: SimulationResult | None = None
        self.current_time: float = 0.0
        self.playing: bool = False
        self.playback_rate: float = 1.0
        self._has_valid_sim: bool = False

        self._elapsed = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.advance)

        self._build_ui()
        self._setup_shortcuts()
        self.setStyleSheet(DARK_STYLESHEET)
        self.calculate()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        # Header
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        heading = QLabel("Projectile Motion Studio")
        heading.setObjectName("heading")
        subtitle = QLabel(
            "RK4 Numerical Solver • ISA Standard Atmosphere • Quadratic Drag, Magnus Spin, Wind & Buoyancy"
        )
        subtitle.setObjectName("subtitle")
        title_box.addWidget(heading)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        self.status = QLabel("READY")
        self.status.setObjectName("status")
        header.addWidget(self.status, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(header)

        # Body
        body = QHBoxLayout()
        body.setSpacing(14)
        root.addLayout(body, 1)

        body.addWidget(self._build_control_panel())
        body.addLayout(self._build_right_panel(), 1)

    def _build_control_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(360)
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(6, 12, 6, 12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        cv = QVBoxLayout(container)
        cv.setContentsMargins(12, 4, 12, 4)
        cv.setSpacing(10)

        # Presets
        cv.addWidget(self._section_title("PROJECTILE PRESET"))
        self.preset_field = LabeledComboField(
            label="Preset object",
            items=list(PRESETS.keys()),
            default_text="Custom",
            tooltip=(
                "Select a real-world projectile with realistic mass, diameter, "
                "drag coefficient (C_d), launch speed, angle, and spin."
            ),
        )
        self.preset_field.combo.currentTextChanged.connect(self._apply_preset)
        cv.addWidget(self.preset_field)

        # Initial Conditions & Body
        cv.addWidget(self._separator())
        cv.addWidget(self._section_title("INITIAL CONDITIONS & BODY"))

        self.speed_field = ParameterField(
            label="Initial speed (v₀)",
            default=30.0,
            minimum=0.1,
            maximum=3000.0,
            decimals=2,
            suffix=" m/s",
            step=1.0,
            tooltip=(
                "Launch speed magnitude at t = 0 (m/s).\n"
                "Higher speed increases range, peak height, and aerodynamic drag "
                "(drag grows with v²)."
            ),
        )
        self.angle_field = ParameterField(
            label="Launch angle (θ)",
            default=45.0,
            minimum=-89.9,
            maximum=90.0,
            decimals=2,
            suffix="°",
            step=1.0,
            tooltip=(
                "Launch elevation angle relative to horizontal (-89.9° to 90°).\n"
                "45° maximizes range in vacuum; with air drag, the optimal angle is "
                "usually lower (around 30°–42°). Negative angles require y₀ > 0."
            ),
        )
        self.height_field = ParameterField(
            label="Launch height (y₀)",
            default=0.0,
            minimum=0.0,
            maximum=100_000.0,
            decimals=2,
            suffix=" m",
            step=1.0,
            tooltip=(
                "Initial vertical altitude above flat ground y = 0 (m).\n"
                "Increasing y₀ extends flight time and range, and allows downward launches."
            ),
        )
        self.mass_field = ParameterField(
            label="Mass (m)",
            default=1.0,
            minimum=0.0001,
            maximum=100_000.0,
            decimals=4,
            suffix=" kg",
            step=0.1,
            tooltip=(
                "Projectile mass in kilograms (kg).\n"
                "Heavier projectiles have higher inertia and resist air drag, wind, "
                "and Magnus forces much better (a_drag ∝ 1/m)."
            ),
        )
        self.diameter_field = ParameterField(
            label="Diameter (d)",
            default=0.10,
            minimum=0.001,
            maximum=10.0,
            decimals=4,
            suffix=" m",
            step=0.01,
            tooltip=(
                "Spherical projectile diameter in meters (m).\n"
                "Determines cross-sectional area A = π(d/2)² and volume V = 4/3 π(d/2)³. "
                "Larger diameter increases drag, Magnus lift, and buoyancy."
            ),
        )

        for field in (self.speed_field, self.angle_field, self.height_field, self.mass_field, self.diameter_field):
            cv.addWidget(field)

        # Environment & Forces
        cv.addWidget(self._separator())
        cv.addWidget(self._section_title("ENVIRONMENT & FORCES"))

        self.planet_field = LabeledComboField(
            label="Gravitational body",
            items=list(PLANET_GRAVITY.keys()) + ["Custom"],
            default_text="Earth (9.80665 m/s²)",
            tooltip="Select a celestial body to automatically set its surface gravitational acceleration.",
        )
        self.planet_field.combo.currentTextChanged.connect(self._planet_changed)
        cv.addWidget(self.planet_field)

        self.gravity_field = ParameterField(
            label="Surface gravity (g₀)",
            default=STANDARD_GRAVITY,
            minimum=0.01,
            maximum=100.0,
            decimals=5,
            suffix=" m/s²",
            step=0.1,
            tooltip=(
                "Downward gravitational acceleration at y = 0 (m/s²).\n"
                "Lower gravity produces higher arcs, longer flight times, and greater range."
            ),
        )
        cv.addWidget(self.gravity_field)

        self.alt_gravity_field = CheckOptionField(
            label="Inverse-square gravity g(y)",
            default_checked=False,
            tooltip=(
                "When enabled, gravity decreases with altitude according to Newton's law:\n"
                "g(y) = g₀ · (R / (R + y))². Noticeable for high-altitude trajectories."
            ),
        )
        cv.addWidget(self.alt_gravity_field)

        self.air_drag_field = CheckOptionField(
            label="Enable air resistance (Aerodynamics)",
            default_checked=True,
            tooltip=(
                "Toggles all atmospheric forces: quadratic drag, wind, Magnus spin, and buoyancy.\n"
                "Disable to simulate ideal vacuum motion."
            ),
        )
        self.air_drag_field.checkbox.toggled.connect(self._toggle_aero_fields)
        cv.addWidget(self.air_drag_field)

        self.cd_field = ParameterField(
            label="Drag coefficient (C_d)",
            default=0.47,
            minimum=0.0,
            maximum=3.0,
            decimals=3,
            suffix="",
            step=0.05,
            tooltip=(
                "Dimensionless aerodynamic drag coefficient.\n"
                "Typical values: ~0.47 (smooth sphere), ~0.25 (golf/soccer ball), "
                "~0.18 (streamlined shell), ~1.28 (flat plate)."
            ),
        )
        self.wind_x_field = ParameterField(
            label="Horizontal wind (w_x)",
            default=0.0,
            minimum=-150.0,
            maximum=150.0,
            decimals=2,
            suffix=" m/s",
            step=1.0,
            tooltip=(
                "Horizontal wind velocity (m/s). Positive = tailwind (pushes right), "
                "negative = headwind (pushes left)."
            ),
        )
        self.wind_y_field = ParameterField(
            label="Vertical wind (w_y)",
            default=0.0,
            minimum=-150.0,
            maximum=150.0,
            decimals=2,
            suffix=" m/s",
            step=1.0,
            tooltip=(
                "Vertical wind velocity (m/s). Positive = updraft (increases hang time), "
                "negative = downdraft."
            ),
        )
        self.spin_rpm_field = ParameterField(
            label="Backspin / Topspin (ω)",
            default=0.0,
            minimum=-15_000.0,
            maximum=15_000.0,
            decimals=0,
            suffix=" RPM",
            step=100.0,
            tooltip=(
                "Projectile spin rate around the z-axis in RPM (Magnus effect).\n"
                "Positive = backspin (upward lift, extends carry); negative = topspin (pushes down)."
            ),
        )

        for field in (self.cd_field, self.wind_x_field, self.wind_y_field, self.spin_rpm_field):
            cv.addWidget(field)

        self.isa_field = CheckOptionField(
            label="ISA altitude air density ρ(y)",
            default_checked=True,
            tooltip=(
                "Uses the International Standard Atmosphere (ISA) model so air density ρ(y) "
                "decreases naturally with altitude instead of staying fixed at 1.225 kg/m³."
            ),
        )
        self.buoyancy_field = CheckOptionField(
            label="Archimedes buoyancy force",
            default_checked=True,
            tooltip=(
                "Applies upward buoyant force equal to the weight of displaced air (ρ·V·g). "
                "Most noticeable for very light objects like ping-pong balls."
            ),
        )
        self.compare_ideal_field = CheckOptionField(
            label="Show vacuum reference curve",
            default_checked=True,
            tooltip="Overlays the ideal (no-drag, uniform-gravity) parabola as a dashed gray reference.",
        )

        cv.addWidget(self.isa_field)
        cv.addWidget(self.buoyancy_field)
        cv.addWidget(self.compare_ideal_field)

        # Action buttons
        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self.apply_btn = QPushButton("Apply & Simulate")
        self.apply_btn.setObjectName("primaryButton")
        self.apply_btn.clicked.connect(self.calculate)

        self.reset_all_btn = QPushButton("Reset All")
        self.reset_all_btn.setObjectName("resetAllButton")
        self.reset_all_btn.setToolTip("Reset all parameters and options to their default values")
        self.reset_all_btn.clicked.connect(self.reset_all_defaults)

        action_row.addWidget(self.apply_btn, 2)
        action_row.addWidget(self.reset_all_btn, 1)
        cv.addLayout(action_row)

        # Playback
        cv.addWidget(self._separator())
        cv.addWidget(self._section_title("PLAYBACK"))

        self.play_btn = QPushButton("▶   Play  [Space]")
        self.play_btn.setObjectName("playButton")
        self.play_btn.clicked.connect(self.toggle_play)
        cv.addWidget(self.play_btn)

        controls_row = QHBoxLayout()
        self.reset_btn = QPushButton("↺  Reset [R]")
        self.reset_btn.clicked.connect(self.reset_simulation)
        self.step_btn = QPushButton("Step 0.05 s →")
        self.step_btn.clicked.connect(self._step_forward)
        controls_row.addWidget(self.reset_btn)
        controls_row.addWidget(self.step_btn)
        cv.addLayout(controls_row)

        rate_label = QLabel("Playback speed")
        rate_label.setObjectName("fieldLabel")
        cv.addWidget(rate_label)

        self.rate_combo = NoWheelComboBox()
        self.rate_combo.addItems(["0.25×", "0.5×", "1×", "2×", "4×"])
        self.rate_combo.setCurrentText("1×")
        self.rate_combo.currentTextChanged.connect(self._rate_changed)
        cv.addWidget(self.rate_combo)

        tl_label = QLabel("Timeline")
        tl_label.setObjectName("fieldLabel")
        cv.addWidget(tl_label)

        self.timeline = QSlider(Qt.Orientation.Horizontal)
        self.timeline.setRange(0, 10000)
        self.timeline.setValue(0)
        self.timeline.sliderMoved.connect(self._timeline_moved)
        self.timeline.sliderPressed.connect(self.pause)
        cv.addWidget(self.timeline)

        self.timeline_text = QLabel("0.000 s")
        self.timeline_text.setObjectName("timelineText")
        cv.addWidget(self.timeline_text)

        self.export_btn = QPushButton("Export Trajectory (CSV)")
        self.export_btn.clicked.connect(self.export_csv)
        cv.addWidget(self.export_btn)

        cv.addStretch()
        scroll.setWidget(container)
        outer.addWidget(scroll)
        return panel

    def _build_right_panel(self) -> QVBoxLayout:
        right = QVBoxLayout()
        right.setSpacing(10)

        metrics_grid = QGridLayout()
        metrics_grid.setSpacing(8)
        self.cards: dict[str, MetricCard] = {
            "time": MetricCard("Time", "0.000", "s"),
            "x": MetricCard("Horizontal pos (x)", "0.00", "m"),
            "y": MetricCard("Vertical pos (y)", "0.00", "m"),
            "speed": MetricCard("Speed (|v|)", "0.00", "m/s"),
            "energy": MetricCard("Mech. Energy (E)", "0.00", "J"),
            "vx": MetricCard("Horizontal vel (vx)", "0.00", "m/s"),
            "vy": MetricCard("Vertical vel (vy)", "0.00", "m/s"),
            "ax": MetricCard("Horizontal acc (ax)", "0.00", "m/s²"),
            "ay": MetricCard("Vertical acc (ay)", "-9.81", "m/s²"),
            "rho": MetricCard("Air density (ρ)", "1.225", "kg/m³"),
        }
        for i, card in enumerate(self.cards.values()):
            metrics_grid.addWidget(card, i // 5, i % 5)
        right.addLayout(metrics_grid)

        self.plot_widget = TrajectoryPlotWidget()
        right.addWidget(self.plot_widget, 1)

        footer = QHBoxLayout()
        self.summary = QLabel("Range: —    •    Max height: —    •    Flight time: —")
        self.summary.setObjectName("summary")
        footer.addWidget(self.summary)
        footer.addStretch()
        self.impact_label = QLabel("IMPACT: —")
        self.impact_label.setObjectName("summary")
        footer.addWidget(self.impact_label)
        right.addLayout(footer)
        return right

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence(Qt.Key.Key_Space), self, activated=self.toggle_play)
        QShortcut(QKeySequence("R"), self, activated=self.reset_simulation)

    @staticmethod
    def _section_title(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    @staticmethod
    def _separator() -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setObjectName("separator")
        return line

    def _set_status(self, text: str, state: str) -> None:
        self.status.setText(text)
        self.status.setProperty("state", state)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    def _apply_preset(self, name: str) -> None:
        preset = PRESETS.get(name)
        if preset is None or name == "Custom":
            return
        self.mass_field.setValue(preset.mass)
        self.diameter_field.setValue(preset.diameter)
        self.cd_field.setValue(preset.drag_coeff)
        self.speed_field.setValue(preset.speed)
        self.angle_field.setValue(preset.angle_deg)
        self.spin_rpm_field.setValue(preset.spin_rpm)
        self.calculate()

    def _planet_changed(self, name: str) -> None:
        if name in PLANET_GRAVITY:
            self.gravity_field.setValue(PLANET_GRAVITY[name])

    def _toggle_aero_fields(self, enabled: bool) -> None:
        for widget in (
            self.cd_field,
            self.wind_x_field,
            self.wind_y_field,
            self.spin_rpm_field,
            self.isa_field,
            self.buoyancy_field,
        ):
            widget.setEnabled(enabled)

    def _rate_changed(self, text: str) -> None:
        self.playback_rate = float(text.replace("×", ""))

    def reset_all_defaults(self) -> None:
        """Restore every parameter, option, and preset to its default value and re-simulate."""
        self.preset_field.reset_to_default()
        self.planet_field.reset_to_default()
        for field in (
            self.speed_field,
            self.angle_field,
            self.height_field,
            self.mass_field,
            self.diameter_field,
            self.gravity_field,
            self.cd_field,
            self.wind_x_field,
            self.wind_y_field,
            self.spin_rpm_field,
        ):
            field.reset_to_default()

        for opt in (
            self.alt_gravity_field,
            self.air_drag_field,
            self.isa_field,
            self.buoyancy_field,
            self.compare_ideal_field,
        ):
            opt.reset_to_default()

        self.rate_combo.setCurrentText("1×")
        self.calculate()

    def _build_config(self) -> SimulationConfig:
        return SimulationConfig(
            speed=self.speed_field.value(),
            angle_deg=self.angle_field.value(),
            launch_height=self.height_field.value(),
            gravity=self.gravity_field.value(),
            mass=self.mass_field.value(),
            diameter=self.diameter_field.value(),
            drag_coeff=self.cd_field.value(),
            air_resistance=self.air_drag_field.isChecked(),
            isa_atmosphere=self.isa_field.isChecked(),
            altitude_gravity=self.alt_gravity_field.isChecked(),
            buoyancy=self.buoyancy_field.isChecked(),
            wind_x=self.wind_x_field.value(),
            wind_y=self.wind_y_field.value(),
            spin_rpm=self.spin_rpm_field.value(),
        )

    def calculate(self) -> None:
        self.pause()
        config = self._build_config()
        error = validate_config(config)
        if error is not None:
            self._has_valid_sim = False
            self._set_status("INVALID PARAMETERS", "invalid")
            self.summary.setText(error)
            self.impact_label.setText("IMPACT: —")
            return

        self.result = run_simulation(config)
        self._has_valid_sim = True

        ideal_result: SimulationResult | None = None
        if self.compare_ideal_field.isChecked() and (config.air_resistance or config.altitude_gravity):
            ideal_cfg = replace(config, air_resistance=False, altitude_gravity=False)
            ideal_result = run_simulation(ideal_cfg)

        self.plot_widget.set_trajectories(self.result, ideal_result)

        r = self.result
        self.summary.setText(
            f"Range: {r.range_x:.2f} m   •   Max height: {r.max_height:.2f} m (t={r.time_to_apex:.2f} s)   •   "
            f"Flight time: {r.flight_time:.3f} s"
        )
        self.impact_label.setText(
            f"IMPACT: {r.impact_speed:.2f} m/s @ {r.impact_angle_deg:.1f}°   •   "
            f"ΔE_mech: {r.mechanical_energy_change:+.1f} J   •   W_drag: {r.drag_work:+.1f} J"
        )
        self._set_status("READY", "ready")
        self.seek(0.0)

    def update_state(self) -> None:
        if self.result is None:
            return
        state = self.result.state_at(self.current_time)
        values = {
            "time": f"{state.t:.3f}",
            "x": f"{state.x:.2f}",
            "y": f"{state.y:.2f}",
            "speed": f"{state.speed:.2f}",
            "energy": f"{state.mechanical_energy:.1f}",
            "vx": f"{state.vx:.2f}",
            "vy": f"{state.vy:.2f}",
            "ax": f"{state.ax:.2f}",
            "ay": f"{state.ay:.2f}",
            "rho": f"{state.air_density:.4f}",
        }
        for key, value in values.items():
            self.cards[key].set_value(value)

        ft = self.result.flight_time
        self.timeline_text.setText(f"{state.t:.3f} s / {ft:.3f} s")
        self.plot_widget.update_dynamic_state(self.result, state)

        slider_val = round(10000 * state.t / ft) if ft > 1e-12 else 0
        self.timeline.blockSignals(True)
        self.timeline.setValue(slider_val)
        self.timeline.blockSignals(False)

    def seek(self, t: float) -> None:
        if self.result is None:
            return
        self.current_time = min(max(t, 0.0), self.result.flight_time)
        self.update_state()
        if math.isclose(self.current_time, self.result.flight_time, rel_tol=0.0, abs_tol=1e-9):
            self.pause()
            self._set_status("LANDED", "landed")
        elif self.playing:
            self._set_status("SIMULATING", "simulating")
        else:
            self._set_status("READY", "ready")

    def _step_forward(self) -> None:
        if not self._has_valid_sim:
            return
        self.pause()
        self.seek(self.current_time + 0.05)

    def _timeline_moved(self, value: int) -> None:
        if self.result is not None:
            self.seek(self.result.flight_time * value / 10000.0)

    def toggle_play(self) -> None:
        if not self._has_valid_sim or self.result is None:
            return
        if self.playing:
            self.pause()
            self._set_status("PAUSED", "ready")
        else:
            if self.current_time >= self.result.flight_time:
                self.seek(0.0)
            self.playing = True
            self.play_btn.setText("Ⅱ   Pause  [Space]")
            self.play_btn.setProperty("playing", "true")
            self.play_btn.style().unpolish(self.play_btn)
            self.play_btn.style().polish(self.play_btn)
            self._set_status("SIMULATING", "simulating")
            self._elapsed.start()
            self.timer.start()

    def pause(self) -> None:
        self.playing = False
        self.timer.stop()
        self.play_btn.setText("▶   Play  [Space]")
        self.play_btn.setProperty("playing", "false")
        self.play_btn.style().unpolish(self.play_btn)
        self.play_btn.style().polish(self.play_btn)

    def advance(self) -> None:
        elapsed_s = self._elapsed.restart() / 1000.0
        self.seek(self.current_time + elapsed_s * self.playback_rate)

    def reset_simulation(self) -> None:
        if not self._has_valid_sim:
            return
        self.pause()
        self.seek(0.0)
        self._set_status("READY", "ready")

    def export_csv(self) -> None:
        if self.result is None or not self._has_valid_sim:
            QMessageBox.warning(self, "Export CSV", "No valid trajectory available to export.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Trajectory Data",
            "trajectory.csv",
            "CSV Files (*.csv)",
        )
        if not path:
            return

        r = self.result
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["t (s)", "x (m)", "y (m)", "vx (m/s)", "vy (m/s)", "ax (m/s^2)", "ay (m/s^2)"])
            for row in zip(r.times, r.xs, r.ys, r.vxs, r.vys, r.axs, r.ays):
                writer.writerow([f"{val:.6f}" for val in row])

    def closeEvent(self, event) -> None:
        self.timer.stop()
        event.accept()
