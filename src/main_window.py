"""Main application window for the Projectile Motion Simulator."""

from __future__ import annotations

import math

from PySide6.QtCore import QElapsedTimer, Qt, QThread, QTimer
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
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.atmosphere import EARTH_RADIUS, PLANET_PRESETS, STANDARD_GRAVITY
from src.io_utils import export_trajectory_csv, load_config_json, save_config_json
from src.physics import (
    PRESETS,
    DragModel,
    SimulationConfig,
    SimulationResult,
    SolverMethod,
    validate_config,
)
from src.styles import DARK_STYLESHEET
from src.version import APP_NAME, APP_VERSION
from src.widgets import (
    AtmospherePlotWidget,
    CheckOptionField,
    ComparisonSweepWidget,
    EnergyPlotWidget,
    KinematicsPlotWidget,
    LabeledComboField,
    MetricCard,
    NoWheelComboBox,
    ParameterField,
    TrajectoryPlotWidget,
)
from src.worker import SimulationWorker

_SOLVER_OPTIONS: dict[str, SolverMethod] = {
    "Auto (Analytical / RK45)": SolverMethod.AUTO,
    "Adaptive RK45 (Dormand-Prince)": SolverMethod.RK45,
    "Fixed-Step RK4 (Reference)": SolverMethod.RK4,
}

_DRAG_MODEL_OPTIONS: dict[str, DragModel] = {
    "Constant C_d": DragModel.CONSTANT,
    "Morrison Smooth Sphere C_d(Re)": DragModel.MORRISON_SPHERE,
}

_TOLERANCE_OPTIONS: dict[str, tuple[float, float]] = {
    "Standard (rtol=1e-7, atol=1e-9)": (1e-7, 1e-9),
    "High Precision (rtol=1e-9, atol=1e-11)": (1e-9, 1e-11),
    "Fast (rtol=1e-5, atol=1e-7)": (1e-5, 1e-7),
}


class MainWindow(QMainWindow):
    """Primary GUI window coordinating physical parameters, threaded solving, playback, and telemetry."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} — Realistic Physics Engine")
        self.resize(1500, 950)
        self.setMinimumSize(1180, 780)

        self.result: SimulationResult | None = None
        self.ideal_result: SimulationResult | None = None
        self.pinned_result: SimulationResult | None = None
        self.current_time: float = 0.0
        self.playing: bool = False
        self.playback_rate: float = 1.0
        self._has_valid_sim: bool = False
        self._suppress_dirty: bool = False

        self._run_id: int = 0
        self._worker_thread: QThread | None = None
        self._worker: SimulationWorker | None = None

        self._elapsed = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.advance)

        self._build_ui()
        self._setup_shortcuts()
        self._connect_dirty_tracking()
        self.setStyleSheet(DARK_STYLESHEET)
        self.calculate()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(10)

        # Header
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        heading = QLabel(APP_NAME)
        heading.setObjectName("heading")
        subtitle = QLabel(
            "Adaptive Dormand-Prince RK45 & Fixed RK4 • U.S. Standard Atmosphere 1976 • Drag, Magnus, Wind & Buoyancy"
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

        # Error banner (hidden unless validation or integration fails)
        self.error_banner = QLabel("")
        self.error_banner.setObjectName("errorBanner")
        self.error_banner.setWordWrap(True)
        self.error_banner.setVisible(False)
        root.addWidget(self.error_banner)

        # Body
        body = QHBoxLayout()
        body.setSpacing(14)
        root.addLayout(body, 1)

        body.addWidget(self._build_control_panel())
        body.addLayout(self._build_right_panel(), 1)

    def _build_control_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(370)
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
            minimum=0.05,
            maximum=5000.0,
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
            minimum=-90.0,
            maximum=90.0,
            decimals=2,
            suffix="°",
            step=1.0,
            tooltip=(
                "Launch elevation angle relative to horizontal (-90° to 90°).\n"
                "45° maximizes range in vacuum; with air drag, the optimal angle is "
                "usually lower (30°–42°). Angles <= 0° require launch height y₀ > 0."
            ),
        )
        self.height_field = ParameterField(
            label="Launch height (y₀)",
            default=0.0,
            minimum=0.0,
            maximum=85_000.0,
            decimals=2,
            suffix=" m",
            step=1.0,
            tooltip=(
                "Initial vertical altitude above flat ground y = 0 (m).\n"
                "Increasing y₀ extends flight time and range, and permits downward launches."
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
                "and Magnus forces better (a_drag ∝ 1/m)."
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
                "Determines reference area A = π(d/2)² and displaced volume V = 4/3 π(d/2)³."
            ),
        )

        for field in (self.speed_field, self.angle_field, self.height_field, self.mass_field, self.diameter_field):
            cv.addWidget(field)

        # Environment & Forces
        cv.addWidget(self._separator())
        cv.addWidget(self._section_title("ENVIRONMENT & FORCES"))

        self.planet_field = LabeledComboField(
            label="Gravitational body",
            items=list(PLANET_PRESETS.keys()) + ["Custom"],
            default_text="Earth (9.80665 m/s²)",
            tooltip="Select a celestial body to automatically set its surface gravity g₀ and mean radius R.",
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
            tooltip="Downward gravitational acceleration at ground level y = 0 (m/s²).",
        )
        self.radius_field = ParameterField(
            label="Planetary radius (R)",
            default=EARTH_RADIUS,
            minimum=1_000.0,
            maximum=200_000_000.0,
            decimals=0,
            suffix=" m",
            step=10_000.0,
            tooltip="Mean planetary radius in meters (m), used for inverse-square gravity g(y) = g₀·(R/(R+y))².",
        )
        cv.addWidget(self.gravity_field)
        cv.addWidget(self.radius_field)

        self.alt_gravity_field = CheckOptionField(
            label="Inverse-square gravity g(y)",
            default_checked=False,
            tooltip=(
                "Models altitude-dependent gravity g(y) = g₀·(R/(R+y))² with consistent "
                "gravitational potential energy U(y) = m·g₀·R·y/(R+y)."
            ),
        )
        cv.addWidget(self.alt_gravity_field)

        self.air_drag_field = CheckOptionField(
            label="Enable air resistance (Aerodynamics)",
            default_checked=True,
            tooltip=(
                "Toggles atmospheric forces: quadratic drag, wind, simplified Magnus spin, and buoyancy.\n"
                "Disable to simulate ideal vacuum motion."
            ),
        )
        self.air_drag_field.checkbox.toggled.connect(self._toggle_aero_fields)
        cv.addWidget(self.air_drag_field)

        self.drag_model_field = LabeledComboField(
            label="Drag coefficient model",
            items=list(_DRAG_MODEL_OPTIONS.keys()),
            default_text="Constant C_d",
            tooltip=(
                "Constant C_d uses the fixed value below.\n"
                "Morrison Smooth Sphere computes C_d(Re) from Reynolds number (valid up to Re = 10⁶)."
            ),
        )
        self.drag_model_field.combo.currentTextChanged.connect(self._toggle_cd_field)
        cv.addWidget(self.drag_model_field)

        self.cd_field = ParameterField(
            label="Drag coefficient (C_d)",
            default=0.47,
            minimum=0.0,
            maximum=3.0,
            decimals=3,
            suffix="",
            step=0.05,
            tooltip=(
                "Constant aerodynamic drag coefficient approximation.\n"
                "Typical sphere ~0.47, golf/soccer ball ~0.25, streamlined shell ~0.18."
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
            tooltip="Horizontal wind velocity (m/s). Positive = tailwind (+x), negative = headwind (-x).",
        )
        self.wind_y_field = ParameterField(
            label="Vertical wind (w_y)",
            default=0.0,
            minimum=-150.0,
            maximum=150.0,
            decimals=2,
            suffix=" m/s",
            step=1.0,
            tooltip="Vertical wind velocity (m/s). Positive = updraft (+y), negative = downdraft (-y).",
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
                "Spin rate around z-axis in RPM (simplified empirical Magnus sphere model: C_L = S/(2S+1)).\n"
                "Positive = backspin (upward lift); negative = topspin (downward force)."
            ),
        )

        for field in (self.cd_field, self.wind_x_field, self.wind_y_field, self.spin_rpm_field):
            cv.addWidget(field)

        self.isa_field = CheckOptionField(
            label="ISA 1976 air density ρ(y) (0–86 km)",
            default_checked=True,
            tooltip=(
                "7-layer U.S. Standard Atmosphere 1976 (0–86 km geometric altitude).\n"
                "Above 86 km, continuum density is treated as 0 kg/m³."
            ),
        )
        self.buoyancy_field = CheckOptionField(
            label="Archimedes buoyancy force",
            default_checked=True,
            tooltip="Applies upward buoyant force ρ(y)·V·g(y) from displaced air volume.",
        )
        self.compare_ideal_field = CheckOptionField(
            label="Show vacuum reference curve",
            default_checked=True,
            tooltip="Overlays the exact analytical vacuum parabola as a dashed gray reference.",
        )

        cv.addWidget(self.isa_field)
        cv.addWidget(self.buoyancy_field)
        cv.addWidget(self.compare_ideal_field)

        # Solver settings
        cv.addWidget(self._separator())
        cv.addWidget(self._section_title("NUMERICAL SOLVER"))

        self.solver_field = LabeledComboField(
            label="Integration method",
            items=list(_SOLVER_OPTIONS.keys()),
            default_text="Auto (Analytical / RK45)",
            tooltip=(
                "Auto selects exact analytical solution in uniform-gravity vacuum and adaptive "
                "Dormand-Prince RK45 when atmospheric or altitude-gravity forces are active."
            ),
        )
        self.tol_field = LabeledComboField(
            label="RK45 accuracy tolerance",
            items=list(_TOLERANCE_OPTIONS.keys()),
            default_text="Standard (rtol=1e-7, atol=1e-9)",
            tooltip="Relative and absolute local error tolerances controlling Dormand-Prince RK45 step adaptation.",
        )
        cv.addWidget(self.solver_field)
        cv.addWidget(self.tol_field)

        # Simulation Actions
        action_row = QHBoxLayout()
        action_row.setSpacing(6)
        self.apply_btn = QPushButton("Apply & Simulate")
        self.apply_btn.setObjectName("primaryButton")
        self.apply_btn.clicked.connect(self.calculate)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("cancelButton")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_simulation)

        self.reset_all_btn = QPushButton("Reset All")
        self.reset_all_btn.setObjectName("resetAllButton")
        self.reset_all_btn.setToolTip("Reset all parameters and options to their default values")
        self.reset_all_btn.clicked.connect(self.reset_all_defaults)

        action_row.addWidget(self.apply_btn, 2)
        action_row.addWidget(self.cancel_btn, 1)
        action_row.addWidget(self.reset_all_btn, 1)
        cv.addLayout(action_row)

        # Playback
        cv.addWidget(self._separator())
        cv.addWidget(self._section_title("PLAYBACK & DATA"))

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

        # Pin / Save / Load / Export
        pin_row = QHBoxLayout()
        self.pin_btn = QPushButton("Pin Run")
        self.pin_btn.setToolTip("Pin the current trajectory to compare against future runs")
        self.pin_btn.clicked.connect(self.pin_current_run)
        self.clear_pin_btn = QPushButton("Clear Pin")
        self.clear_pin_btn.clicked.connect(self.clear_pinned_run)
        pin_row.addWidget(self.pin_btn)
        pin_row.addWidget(self.clear_pin_btn)
        cv.addLayout(pin_row)

        io_row = QHBoxLayout()
        self.save_cfg_btn = QPushButton("Save JSON")
        self.save_cfg_btn.clicked.connect(self.save_config_dialog)
        self.load_cfg_btn = QPushButton("Load JSON")
        self.load_cfg_btn.clicked.connect(self.load_config_dialog)
        io_row.addWidget(self.save_cfg_btn)
        io_row.addWidget(self.load_cfg_btn)
        cv.addLayout(io_row)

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
            "time": MetricCard("Time", "—", "s"),
            "x": MetricCard("Horizontal pos (x)", "—", "m"),
            "y": MetricCard("Vertical pos (y)", "—", "m"),
            "speed": MetricCard("Speed (|v|)", "—", "m/s"),
            "energy": MetricCard("Mech. Energy (E)", "—", "J"),
            "vx": MetricCard("Horizontal vel (vx)", "—", "m/s"),
            "vy": MetricCard("Vertical vel (vy)", "—", "m/s"),
            "ax": MetricCard("Horizontal acc (ax)", "—", "m/s²"),
            "ay": MetricCard("Vertical acc (ay)", "—", "m/s²"),
            "rho": MetricCard("Air density (ρ)", "—", "kg/m³"),
        }
        for i, card in enumerate(self.cards.values()):
            metrics_grid.addWidget(card, i // 5, i % 5)
        right.addLayout(metrics_grid)

        self.tabs = QTabWidget()
        self.plot_widget = TrajectoryPlotWidget()
        self.kinematics_widget = KinematicsPlotWidget()
        self.energy_widget = EnergyPlotWidget()
        self.atmosphere_widget = AtmospherePlotWidget()
        self.compare_sweep_widget = ComparisonSweepWidget(self._safe_current_config)

        self.tabs.addTab(self.plot_widget, "Trajectory (y vs x)")
        self.tabs.addTab(self.kinematics_widget, "Kinematics vs Time")
        self.tabs.addTab(self.energy_widget, "Energy & Work")
        self.tabs.addTab(self.atmosphere_widget, "Atmosphere (ISA 1976)")
        self.tabs.addTab(self.compare_sweep_widget, "Compare & Sweep")
        right.addWidget(self.tabs, 1)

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

    def _connect_dirty_tracking(self) -> None:
        for field in (
            self.speed_field,
            self.angle_field,
            self.height_field,
            self.mass_field,
            self.diameter_field,
            self.gravity_field,
            self.radius_field,
            self.cd_field,
            self.wind_x_field,
            self.wind_y_field,
            self.spin_rpm_field,
        ):
            field.valueChanged.connect(self._mark_outdated)

        for combo_field in (self.planet_field, self.drag_model_field, self.solver_field, self.tol_field):
            combo_field.combo.currentTextChanged.connect(self._mark_outdated)

        for check_field in (
            self.alt_gravity_field,
            self.air_drag_field,
            self.isa_field,
            self.buoyancy_field,
            self.compare_ideal_field,
        ):
            check_field.checkbox.toggled.connect(self._mark_outdated)

    def _mark_outdated(self, *_args) -> None:
        if self._suppress_dirty or self._worker_thread is not None:
            return
        if self._has_valid_sim:
            self._set_status("PARAMS CHANGED", "outdated")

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

    def _set_result_controls_enabled(self, enabled: bool) -> None:
        for widget in (self.play_btn, self.reset_btn, self.step_btn, self.timeline, self.export_btn, self.pin_btn):
            widget.setEnabled(enabled)

    def _clear_stale_outputs(self, status_text: str, state_name: str, error_msg: str) -> None:
        """Remove any stale plots/telemetry when validation or integration fails."""
        self.pause()
        self.result = None
        self.ideal_result = None
        self._has_valid_sim = False
        self._set_result_controls_enabled(False)

        for card in self.cards.values():
            card.set_value("—")
        self.timeline.blockSignals(True)
        self.timeline.setValue(0)
        self.timeline.blockSignals(False)
        self.timeline_text.setText("—")

        self.plot_widget.clear_plots()
        self.kinematics_widget.clear_plots()
        self.energy_widget.clear_plots()
        self.atmosphere_widget.update_profile(None)
        self.compare_sweep_widget.update_comparison(None, self.pinned_result, None)

        self._set_status(status_text, state_name)
        self.error_banner.setText(error_msg)
        self.error_banner.setVisible(True)
        self.summary.setText("Range: —    •    Max height: —    •    Flight time: —")
        self.impact_label.setText("IMPACT: —")

    def _apply_preset(self, name: str) -> None:
        preset = PRESETS.get(name)
        if preset is None or name == "Custom":
            return
        self._suppress_dirty = True
        try:
            self.mass_field.setValue(preset.mass)
            self.diameter_field.setValue(preset.diameter)
            self.cd_field.setValue(preset.drag_coeff)
            self.speed_field.setValue(preset.speed)
            self.angle_field.setValue(preset.angle_deg)
            self.spin_rpm_field.setValue(preset.spin_rpm)
        finally:
            self._suppress_dirty = False
        self.calculate()

    def _planet_changed(self, name: str) -> None:
        preset = PLANET_PRESETS.get(name)
        if preset is not None:
            self._suppress_dirty = True
            try:
                self.gravity_field.setValue(preset.gravity)
                self.radius_field.setValue(preset.radius)
            finally:
                self._suppress_dirty = False

    def _toggle_aero_fields(self, enabled: bool) -> None:
        for widget in (
            self.drag_model_field,
            self.wind_x_field,
            self.wind_y_field,
            self.spin_rpm_field,
            self.isa_field,
            self.buoyancy_field,
        ):
            widget.setEnabled(enabled)
        self._toggle_cd_field()

    def _toggle_cd_field(self, *_args) -> None:
        aero_on = self.air_drag_field.isChecked()
        drag_model = _DRAG_MODEL_OPTIONS[self.drag_model_field.combo.currentText()]
        self.cd_field.setEnabled(aero_on and drag_model == DragModel.CONSTANT)

    def _rate_changed(self, text: str) -> None:
        self.playback_rate = float(text.replace("×", ""))

    def _apply_config_to_ui(self, cfg: SimulationConfig) -> None:
        """Populate every UI input from a validated SimulationConfig."""
        self._suppress_dirty = True
        try:
            self.preset_field.combo.setCurrentText("Custom")
            self.planet_field.combo.setCurrentText("Custom")
            for label, p in PLANET_PRESETS.items():
                if math.isclose(cfg.gravity, p.gravity, rel_tol=1e-6) and math.isclose(cfg.planet_radius, p.radius, rel_tol=1e-6):
                    self.planet_field.combo.setCurrentText(label)
                    break

            self.speed_field.setValue(cfg.speed)
            self.angle_field.setValue(cfg.angle_deg)
            self.height_field.setValue(cfg.launch_height)
            self.mass_field.setValue(cfg.mass)
            self.diameter_field.setValue(cfg.diameter)
            self.gravity_field.setValue(cfg.gravity)
            self.radius_field.setValue(cfg.planet_radius)
            self.cd_field.setValue(cfg.drag_coeff)
            self.wind_x_field.setValue(cfg.wind_x)
            self.wind_y_field.setValue(cfg.wind_y)
            self.spin_rpm_field.setValue(cfg.spin_rpm)

            self.alt_gravity_field.setChecked(cfg.altitude_gravity)
            self.air_drag_field.setChecked(cfg.air_resistance)
            self.isa_field.setChecked(cfg.isa_atmosphere)
            self.buoyancy_field.setChecked(cfg.buoyancy)

            for lbl, model in _DRAG_MODEL_OPTIONS.items():
                if model == cfg.drag_model:
                    self.drag_model_field.combo.setCurrentText(lbl)
                    break
            for lbl, solver in _SOLVER_OPTIONS.items():
                if solver == cfg.solver:
                    self.solver_field.combo.setCurrentText(lbl)
                    break
            for lbl, (rt, at) in _TOLERANCE_OPTIONS.items():
                if math.isclose(cfg.rtol, rt) and math.isclose(cfg.atol, at):
                    self.tol_field.combo.setCurrentText(lbl)
                    break

            self._toggle_aero_fields(cfg.air_resistance)
        finally:
            self._suppress_dirty = False

    def reset_all_defaults(self) -> None:
        """Restore every parameter, option, and preset to defaults and re-simulate."""
        self._suppress_dirty = True
        try:
            self.preset_field.reset_to_default()
            self.planet_field.reset_to_default()
            for field in (
                self.speed_field,
                self.angle_field,
                self.height_field,
                self.mass_field,
                self.diameter_field,
                self.gravity_field,
                self.radius_field,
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

            self.drag_model_field.reset_to_default()
            self.solver_field.reset_to_default()
            self.tol_field.reset_to_default()
            self.rate_combo.setCurrentText("1×")
            self._toggle_aero_fields(True)
        finally:
            self._suppress_dirty = False
        self.calculate()

    def _build_config(self) -> SimulationConfig:
        rtol, atol = _TOLERANCE_OPTIONS[self.tol_field.combo.currentText()]
        return SimulationConfig(
            speed=self.speed_field.value(),
            angle_deg=self.angle_field.value(),
            launch_height=self.height_field.value(),
            gravity=self.gravity_field.value(),
            planet_radius=self.radius_field.value(),
            mass=self.mass_field.value(),
            diameter=self.diameter_field.value(),
            drag_coeff=self.cd_field.value(),
            drag_model=_DRAG_MODEL_OPTIONS[self.drag_model_field.combo.currentText()],
            air_resistance=self.air_drag_field.isChecked(),
            isa_atmosphere=self.isa_field.isChecked(),
            altitude_gravity=self.alt_gravity_field.isChecked(),
            buoyancy=self.buoyancy_field.isChecked(),
            wind_x=self.wind_x_field.value(),
            wind_y=self.wind_y_field.value(),
            spin_rpm=self.spin_rpm_field.value(),
            solver=_SOLVER_OPTIONS[self.solver_field.combo.currentText()],
            rtol=rtol,
            atol=atol,
        )

    def _safe_current_config(self) -> SimulationConfig | None:
        cfg = self._build_config()
        err = validate_config(cfg)
        if err is not None:
            QMessageBox.warning(self, "Invalid Configuration", err)
            return None
        return cfg

    def _cleanup_worker(self) -> None:
        if self._worker is not None:
            self._worker.request_cancel()
        if self._worker_thread is not None:
            self._worker_thread.quit()
            self._worker_thread.wait(2000)
            self._worker_thread = None
            self._worker = None

    def calculate(self) -> None:
        self.pause()
        config = self._build_config()
        error = validate_config(config)
        if error is not None:
            self._clear_stale_outputs("FAILED (INVALID INPUT)", "failed", error)
            return

        self._cleanup_worker()
        self._run_id += 1
        current_run = self._run_id

        self.error_banner.setVisible(False)
        self._set_status("RUNNING...", "running")
        self.apply_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self._set_result_controls_enabled(False)

        thread = QThread(self)
        worker = SimulationWorker(
            run_id=current_run,
            config=config,
            include_ideal_reference=self.compare_ideal_field.isChecked(),
        )
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._on_worker_finished)
        worker.failed.connect(self._on_worker_failed)
        worker.cancelled.connect(self._on_worker_cancelled)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.cancelled.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)

        self._worker_thread = thread
        self._worker = worker
        thread.start()

    def cancel_simulation(self) -> None:
        if self._worker is not None:
            self._worker.request_cancel()
            self.cancel_btn.setEnabled(False)

    def _on_worker_finished(self, run_id: int, result: SimulationResult, ideal_result: SimulationResult | None) -> None:
        if run_id != self._run_id:
            return
        self._worker_thread = None
        self._worker = None
        self.apply_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)

        self.result = result
        self.ideal_result = ideal_result
        self._has_valid_sim = True
        self._set_result_controls_enabled(True)
        self.error_banner.setVisible(False)

        self.plot_widget.set_trajectories(result, ideal_result, self.pinned_result)
        self.kinematics_widget.set_result(result)
        self.energy_widget.set_result(result)
        self.atmosphere_widget.update_profile(result)
        self.compare_sweep_widget.update_comparison(result, self.pinned_result, ideal_result)

        self.summary.setText(
            f"[{result.solver_used.upper()} • {result.steps_taken} steps]   "
            f"Range: {result.range_x:.2f} m   •   "
            f"Max height: {result.max_height:.2f} m (t={result.time_to_apex:.2f} s)   •   "
            f"Flight time: {result.flight_time:.3f} s"
        )
        self.impact_label.setText(
            f"IMPACT: {result.impact_speed:.2f} m/s @ {result.impact_angle_deg:.1f}°   •   "
            f"ΔE_mech: {result.mechanical_energy_change:+.1f} J   •   W_drag: {result.drag_work:+.1f} J"
        )
        self.seek(0.0)
        self._set_status("READY", "ready")

    def _on_worker_failed(self, run_id: int, status_value: str, message: str) -> None:
        if run_id != self._run_id:
            return
        self._worker_thread = None
        self._worker = None
        self.apply_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self._clear_stale_outputs(f"FAILED ({status_value.upper()})", "failed", message)

    def _on_worker_cancelled(self, run_id: int) -> None:
        if run_id != self._run_id:
            return
        self._worker_thread = None
        self._worker = None
        self.apply_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self._clear_stale_outputs("CANCELLED", "cancelled", "Simulation was cancelled before ground impact.")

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
        self.kinematics_widget.set_time(state.t)
        self.energy_widget.set_time(state.t)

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
            self._set_status("COMPLETED", "completed")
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

    def pin_current_run(self) -> None:
        if not self._has_valid_sim or self.result is None:
            return
        self.pinned_result = self.result
        self.plot_widget.set_pinned_trajectory(self.pinned_result)
        self.compare_sweep_widget.update_comparison(self.result, self.pinned_result, self.ideal_result)

    def clear_pinned_run(self) -> None:
        self.pinned_result = None
        self.plot_widget.set_pinned_trajectory(None)
        self.compare_sweep_widget.update_comparison(self.result, None, self.ideal_result)

    def save_config_dialog(self) -> None:
        cfg = self._safe_current_config()
        if cfg is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Experiment Configuration", "experiment.json", "JSON Files (*.json)")
        if not path:
            return
        try:
            save_config_json(path, cfg, name=self.preset_field.combo.currentText())
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Save Configuration Failed", str(exc))

    def load_config_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Load Experiment Configuration", "", "JSON Files (*.json)")
        if not path:
            return
        try:
            cfg = load_config_json(path)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Load Configuration Failed", str(exc))
            return
        self._apply_config_to_ui(cfg)
        self.calculate()

    def export_csv(self) -> None:
        if self.result is None or not self._has_valid_sim:
            QMessageBox.warning(self, "Export CSV", "No completed simulation available to export.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Trajectory Data", "trajectory.csv", "CSV Files (*.csv)")
        if not path:
            return
        try:
            export_trajectory_csv(path, self.result)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Export CSV Failed", str(exc))

    def closeEvent(self, event) -> None:
        self.timer.stop()
        self._cleanup_worker()
        event.accept()
