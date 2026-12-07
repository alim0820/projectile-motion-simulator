"""Reusable UI widgets and analytical plots for the Projectile Motion Simulator."""

from __future__ import annotations

import math

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCursor, QWheelEvent
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from src.atmosphere import ISA_MAX_GEOMETRIC_ALT_M, isa_atmosphere_state
from src.io_utils import SWEEPABLE_PARAMETERS, run_parameter_sweep
from src.physics import SimulationConfig, SimulationResult, SimulationState


class NoWheelDoubleSpinBox(QDoubleSpinBox):
    """QDoubleSpinBox that ignores mouse wheel events so parent scroll areas scroll smoothly."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()


class NoWheelSpinBox(QSpinBox):
    """QSpinBox that ignores mouse wheel events so parent scroll areas scroll smoothly."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()


class NoWheelComboBox(QComboBox):
    """QComboBox that ignores mouse wheel events so parent scroll areas scroll smoothly."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()


class InfoButton(QToolButton):
    """Circular '?' badge that displays a rich tooltip on hover or click."""

    def __init__(self, tooltip_text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("infoButton")
        self.setText("?")
        self.setFixedSize(18, 18)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip_text)
        self.clicked.connect(self._show_tooltip_on_click)

    def _show_tooltip_on_click(self) -> None:
        QToolTip.showText(QCursor.pos(), self.toolTip(), self)


class ParameterField(QWidget):
    """Parameter input row with '?' info badge, per-field reset, and clear '-' / '+' steppers."""

    valueChanged = Signal(float)

    def __init__(
        self,
        label: str,
        default: float,
        minimum: float,
        maximum: float,
        decimals: int,
        suffix: str,
        tooltip: str,
        step: float | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.default_value = default

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 4)
        layout.setSpacing(4)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        lbl = QLabel(label)
        lbl.setObjectName("fieldLabel")
        header.addWidget(lbl)
        header.addWidget(InfoButton(tooltip))
        header.addStretch()

        self.reset_btn = QToolButton()
        self.reset_btn.setObjectName("fieldResetButton")
        self.reset_btn.setText("↺")
        self.reset_btn.setFixedSize(22, 20)
        self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_btn.setToolTip(f"Reset to default ({default:g}{suffix})")
        self.reset_btn.clicked.connect(self.reset_to_default)
        header.addWidget(self.reset_btn)
        layout.addLayout(header)

        input_row = QHBoxLayout()
        input_row.setContentsMargins(0, 0, 0, 0)
        input_row.setSpacing(4)

        self.spin = NoWheelDoubleSpinBox()
        self.spin.setRange(minimum, maximum)
        self.spin.setDecimals(decimals)
        self.spin.setValue(default)
        self.spin.setSingleStep(step if step is not None else (0.5 if decimals <= 2 else 0.01))
        self.spin.setSuffix(suffix)
        self.spin.setKeyboardTracking(False)
        self.spin.valueChanged.connect(self.valueChanged.emit)

        self.minus_btn = QToolButton()
        self.minus_btn.setObjectName("stepperButton")
        self.minus_btn.setText("−")
        self.minus_btn.setFixedSize(28, 30)
        self.minus_btn.setAutoRepeat(True)
        self.minus_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.minus_btn.setToolTip("Decrease value")
        self.minus_btn.clicked.connect(self.spin.stepDown)

        self.plus_btn = QToolButton()
        self.plus_btn.setObjectName("stepperButton")
        self.plus_btn.setText("+")
        self.plus_btn.setFixedSize(28, 30)
        self.plus_btn.setAutoRepeat(True)
        self.plus_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.plus_btn.setToolTip("Increase value")
        self.plus_btn.clicked.connect(self.spin.stepUp)

        input_row.addWidget(self.spin, 1)
        input_row.addWidget(self.minus_btn)
        input_row.addWidget(self.plus_btn)
        layout.addLayout(input_row)

    def value(self) -> float:
        return self.spin.value()

    def setValue(self, val: float) -> None:
        self.spin.setValue(val)

    def reset_to_default(self) -> None:
        self.spin.setValue(self.default_value)

    def setEnabled(self, enabled: bool) -> None:  # type: ignore[override]
        super().setEnabled(enabled)
        self.spin.setEnabled(enabled)
        self.minus_btn.setEnabled(enabled)
        self.plus_btn.setEnabled(enabled)
        self.reset_btn.setEnabled(enabled)


class LabeledComboField(QWidget):
    """ComboBox field with '?' info badge and per-field reset button."""

    def __init__(
        self,
        label: str,
        items: list[str],
        default_text: str,
        tooltip: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.default_text = default_text

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 4)
        layout.setSpacing(4)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        lbl = QLabel(label)
        lbl.setObjectName("fieldLabel")
        header.addWidget(lbl)
        header.addWidget(InfoButton(tooltip))
        header.addStretch()

        self.reset_btn = QToolButton()
        self.reset_btn.setObjectName("fieldResetButton")
        self.reset_btn.setText("↺")
        self.reset_btn.setFixedSize(22, 20)
        self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_btn.setToolTip(f"Reset to default ({default_text})")
        self.reset_btn.clicked.connect(self.reset_to_default)
        header.addWidget(self.reset_btn)
        layout.addLayout(header)

        self.combo = NoWheelComboBox()
        self.combo.addItems(items)
        self.combo.setCurrentText(default_text)
        layout.addWidget(self.combo)

    def reset_to_default(self) -> None:
        self.combo.setCurrentText(self.default_text)

    def setEnabled(self, enabled: bool) -> None:  # type: ignore[override]
        super().setEnabled(enabled)
        self.combo.setEnabled(enabled)
        self.reset_btn.setEnabled(enabled)


class CheckOptionField(QWidget):
    """Checkbox option with '?' info badge and per-field reset button."""

    def __init__(
        self,
        label: str,
        default_checked: bool,
        tooltip: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.default_checked = default_checked

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 2, 0, 2)
        row.setSpacing(6)

        self.checkbox = QCheckBox(label)
        self.checkbox.setChecked(default_checked)
        row.addWidget(self.checkbox)
        row.addWidget(InfoButton(tooltip))
        row.addStretch()

        self.reset_btn = QToolButton()
        self.reset_btn.setObjectName("fieldResetButton")
        self.reset_btn.setText("↺")
        self.reset_btn.setFixedSize(22, 20)
        self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_btn.setToolTip(f"Reset to default ({'On' if default_checked else 'Off'})")
        self.reset_btn.clicked.connect(self.reset_to_default)
        row.addWidget(self.reset_btn)

    def isChecked(self) -> bool:
        return self.checkbox.isChecked()

    def setChecked(self, checked: bool) -> None:
        self.checkbox.setChecked(checked)

    def reset_to_default(self) -> None:
        self.checkbox.setChecked(self.default_checked)

    def setEnabled(self, enabled: bool) -> None:  # type: ignore[override]
        super().setEnabled(enabled)
        self.checkbox.setEnabled(enabled)
        self.reset_btn.setEnabled(enabled)


class MetricCard(QFrame):
    """Compact telemetry card displaying a labeled physical quantity and SI unit."""

    def __init__(self, title: str, value: str = "—", unit: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("metricCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(2)

        self.title = QLabel(title.upper())
        self.title.setObjectName("metricTitle")
        self.value = QLabel(value)
        self.value.setObjectName("metricValue")
        self.unit = QLabel(unit)
        self.unit.setObjectName("metricUnit")

        layout.addWidget(self.title)
        row = QHBoxLayout()
        row.setSpacing(4)
        row.addWidget(self.value)
        row.addWidget(self.unit)
        row.addStretch()
        layout.addLayout(row)

    def set_value(self, value: str) -> None:
        self.value.setText(value)


def _style_plot(plot: pg.PlotWidget, bottom_label: str, bottom_units: str, left_label: str, left_units: str) -> None:
    """Apply consistent dark scientific styling to a PyQtGraph PlotWidget."""
    plot.setBackground("#111827")
    plot.showGrid(x=True, y=True, alpha=0.22)
    plot.setLabel("bottom", bottom_label, units=bottom_units)
    plot.setLabel("left", left_label, units=left_units)
    plot.getAxis("bottom").setTextPen("#9CA3AF")
    plot.getAxis("left").setTextPen("#9CA3AF")
    plot.getAxis("bottom").setPen("#475569")
    plot.getAxis("left").setPen("#475569")
    plot.setMenuEnabled(False)
    plot.setMouseEnabled(x=True, y=True)


class TrajectoryPlotWidget(QWidget):
    """Interactive 2D trajectory plot with vacuum reference, pinned comparison, markers, and scaled vectors."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._plot_scale: float = 10.0
        self._dense_times: np.ndarray = np.array([], dtype=float)
        self._dense_xs: np.ndarray = np.array([], dtype=float)
        self._dense_ys: np.ndarray = np.array([], dtype=float)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        header = QHBoxLayout()
        note = QLabel("Vector arrows show true direction; lengths are normalized to plot span (read cards for exact SI values).")
        note.setObjectName("mutedNote")
        header.addWidget(note)
        header.addStretch()

        self.aspect_checkbox = QCheckBox("Lock 1:1 Aspect")
        self.aspect_checkbox.setChecked(False)
        self.aspect_checkbox.toggled.connect(self._toggle_aspect)
        header.addWidget(self.aspect_checkbox)
        layout.addLayout(header)

        self.plot = pg.PlotWidget()
        _style_plot(self.plot, "Horizontal position (x)", "m", "Vertical position (y)", "m")
        self.plot.setAspectLocked(False)
        self.plot.addLegend(offset=(10, 10), labelTextColor="#CBD5E1")
        layout.addWidget(self.plot, 1)

        self.ideal_curve = self.plot.plot(
            [], [], pen=pg.mkPen("#64748B", width=2, style=Qt.PenStyle.DashLine), name="Vacuum reference"
        )
        self.pinned_curve = self.plot.plot(
            [], [], pen=pg.mkPen("#C084FC", width=2, style=Qt.PenStyle.DashDotLine), name="Pinned run"
        )
        self.path_curve = self.plot.plot(
            [], [], pen=pg.mkPen("#38BDF8", width=3), name="Predicted path"
        )
        self.trail_curve = self.plot.plot(
            [], [], pen=pg.mkPen("#F59E0B", width=3), name="Elapsed trail"
        )
        self.ground_line = self.plot.plot(
            [], [], pen=pg.mkPen("#475569", width=1, style=Qt.PenStyle.DotLine)
        )
        self.velocity_line = self.plot.plot(
            [], [], pen=pg.mkPen("#34D399", width=2), name="Velocity vector (m/s)"
        )
        self.accel_line = self.plot.plot(
            [], [], pen=pg.mkPen("#F87171", width=2), name="Acceleration vector (m/s²)"
        )
        self.apex_marker = pg.ScatterPlotItem(
            size=10, symbol="d", brush=pg.mkBrush("#FACC15"), pen=pg.mkPen("#FEF08A", width=1.5), name="Apex"
        )
        self.impact_marker = pg.ScatterPlotItem(
            size=11, symbol="x", brush=pg.mkBrush("#FB7185"), pen=pg.mkPen("#FB7185", width=2), name="Impact"
        )
        self.projectile_dot = pg.ScatterPlotItem(
            size=14, brush=pg.mkBrush("#F8FAFC"), pen=pg.mkPen("#38BDF8", width=3)
        )
        self.plot.addItem(self.apex_marker)
        self.plot.addItem(self.impact_marker)
        self.plot.addItem(self.projectile_dot)

    def _toggle_aspect(self, checked: bool) -> None:
        self.plot.setAspectLocked(checked, ratio=1.0)

    def clear_plots(self) -> None:
        """Clear all trajectory data so stale runs are never mistaken for current results."""
        self._dense_times = np.array([], dtype=float)
        self._dense_xs = np.array([], dtype=float)
        self._dense_ys = np.array([], dtype=float)
        for item in (self.ideal_curve, self.path_curve, self.trail_curve, self.velocity_line, self.accel_line, self.ground_line):
            item.setData([], [])
        self.apex_marker.setData([])
        self.impact_marker.setData([])
        self.projectile_dot.setData([])

    def set_pinned_trajectory(self, pinned: SimulationResult | None) -> None:
        """Render or clear the pinned comparison trajectory."""
        if pinned is None:
            self.pinned_curve.setData([], [])
            return
        states = pinned.sample_dense(450)
        self.pinned_curve.setData([s.x for s in states], [s.y for s in states])

    def set_trajectories(
        self,
        result: SimulationResult,
        ideal_result: SimulationResult | None = None,
        pinned_result: SimulationResult | None = None,
    ) -> None:
        """Render the full predicted path, apex/impact markers, and reference overlays."""
        dense = result.sample_dense(450)
        self._dense_times = np.array([s.t for s in dense], dtype=float)
        self._dense_xs = np.array([s.x for s in dense], dtype=float)
        self._dense_ys = np.array([s.y for s in dense], dtype=float)
        self.path_curve.setData(self._dense_xs, self._dense_ys)

        apex_state = result.state_at(result.time_to_apex)
        self.apex_marker.setData([{"pos": (apex_state.x, result.max_height)}])
        self.impact_marker.setData([{"pos": (result.range_x, 0.0)}])

        all_x = list(self._dense_xs)
        all_y = list(self._dense_ys)

        if ideal_result is not None:
            ideal_dense = ideal_result.sample_dense(450)
            ix = [s.x for s in ideal_dense]
            iy = [s.y for s in ideal_dense]
            self.ideal_curve.setData(ix, iy)
            all_x.extend(ix)
            all_y.extend(iy)
        else:
            self.ideal_curve.setData([], [])

        if pinned_result is not None:
            pin_dense = pinned_result.sample_dense(450)
            px = [s.x for s in pin_dense]
            py = [s.y for s in pin_dense]
            self.pinned_curve.setData(px, py)
            all_x.extend(px)
            all_y.extend(py)

        min_x = min(0.0, min(all_x))
        max_x = max(1.0, max(all_x))
        max_y = max(1.0, max(all_y))
        span_x = max(max_x - min_x, 1.0)

        self._plot_scale = max(span_x, max_y, 1.0)
        self.ground_line.setData([min_x - span_x * 0.05, max_x + span_x * 0.08], [0.0, 0.0])
        self.plot.setXRange(min_x - span_x * 0.04, max_x + span_x * 0.08, padding=0)
        self.plot.setYRange(-max(max_y * 0.08, 0.5), max_y * 1.15, padding=0)

    def update_dynamic_state(self, result: SimulationResult, state: SimulationState) -> None:
        """Update the elapsed trail, projectile marker, and normalized vectors."""
        if len(self._dense_times) == 0:
            return
        mask = self._dense_times <= state.t
        xs_trail = np.append(self._dense_xs[mask], state.x)
        ys_trail = np.append(self._dense_ys[mask], state.y)
        self.trail_curve.setData(xs_trail, ys_trail)
        self.projectile_dot.setData([{"pos": (state.x, state.y)}])

        target_vec_len = self._plot_scale * 0.12
        v_mag = max(result.max_speed, state.speed, 1e-6)
        v_scale = target_vec_len / v_mag

        a_mag = max(result.config.gravity, math.hypot(state.ax, state.ay), 1e-6)
        a_scale = (self._plot_scale * 0.08) / a_mag

        self.velocity_line.setData([state.x, state.x + state.vx * v_scale], [state.y, state.y + state.vy * v_scale])
        self.accel_line.setData([state.x, state.x + state.ax * a_scale], [state.y, state.y + state.ay * a_scale])


class KinematicsPlotWidget(QWidget):
    """Time-series plots for position (x, y) and velocity (vx, vy, |v|)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.pos_plot = pg.PlotWidget()
        _style_plot(self.pos_plot, "Time (t)", "s", "Position", "m")
        self.pos_plot.addLegend(offset=(10, 10), labelTextColor="#CBD5E1")
        self.x_curve = self.pos_plot.plot([], [], pen=pg.mkPen("#38BDF8", width=2.5), name="Horizontal x(t) [m]")
        self.y_curve = self.pos_plot.plot([], [], pen=pg.mkPen("#F59E0B", width=2.5), name="Vertical y(t) [m]")
        self.pos_cursor = pg.InfiniteLine(pos=0.0, angle=90, pen=pg.mkPen("#94A3B8", width=1, style=Qt.PenStyle.DashLine))
        self.pos_plot.addItem(self.pos_cursor)

        self.vel_plot = pg.PlotWidget()
        _style_plot(self.vel_plot, "Time (t)", "s", "Velocity", "m/s")
        self.vel_plot.addLegend(offset=(10, 10), labelTextColor="#CBD5E1")
        self.vx_curve = self.vel_plot.plot([], [], pen=pg.mkPen("#34D399", width=2), name="vx(t) [m/s]")
        self.vy_curve = self.vel_plot.plot([], [], pen=pg.mkPen("#FB7185", width=2), name="vy(t) [m/s]")
        self.spd_curve = self.vel_plot.plot([], [], pen=pg.mkPen("#F8FAFC", width=2.5, style=Qt.PenStyle.DotLine), name="Speed |v|(t) [m/s]")
        self.vel_cursor = pg.InfiniteLine(pos=0.0, angle=90, pen=pg.mkPen("#94A3B8", width=1, style=Qt.PenStyle.DashLine))
        self.vel_plot.addItem(self.vel_cursor)

        layout.addWidget(self.pos_plot, 1)
        layout.addWidget(self.vel_plot, 1)

    def set_result(self, result: SimulationResult) -> None:
        dense = result.sample_dense(400)
        ts = [s.t for s in dense]
        self.x_curve.setData(ts, [s.x for s in dense])
        self.y_curve.setData(ts, [s.y for s in dense])
        self.vx_curve.setData(ts, [s.vx for s in dense])
        self.vy_curve.setData(ts, [s.vy for s in dense])
        self.spd_curve.setData(ts, [s.speed for s in dense])
        self.pos_plot.enableAutoRange()
        self.vel_plot.enableAutoRange()

    def set_time(self, t: float) -> None:
        self.pos_cursor.setValue(t)
        self.vel_cursor.setValue(t)

    def clear_plots(self) -> None:
        for curve in (self.x_curve, self.y_curve, self.vx_curve, self.vy_curve, self.spd_curve):
            curve.setData([], [])
        self.pos_cursor.setValue(0.0)
        self.vel_cursor.setValue(0.0)


class EnergyPlotWidget(QWidget):
    """Time-series plot for kinetic, potential, mechanical energy, and drag work."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        note = QLabel("Ground-frame energy balance: ΔE_mech(t) = W_drag(t) + W_buoyancy(t) + W_magnus(t)")
        note.setObjectName("mutedNote")
        layout.addWidget(note)

        self.plot = pg.PlotWidget()
        _style_plot(self.plot, "Time (t)", "s", "Energy / Work", "J")
        self.plot.addLegend(offset=(10, 10), labelTextColor="#CBD5E1")
        self.ke_curve = self.plot.plot([], [], pen=pg.mkPen("#34D399", width=2), name="Kinetic K(t) [J]")
        self.pe_curve = self.plot.plot([], [], pen=pg.mkPen("#38BDF8", width=2), name="Potential U(t) [J]")
        self.me_curve = self.plot.plot([], [], pen=pg.mkPen("#F8FAFC", width=2.5), name="Mechanical E(t) [J]")
        self.dw_curve = self.plot.plot([], [], pen=pg.mkPen("#F87171", width=2, style=Qt.PenStyle.DashLine), name="Drag work W_drag(t) [J]")
        self.cursor = pg.InfiniteLine(pos=0.0, angle=90, pen=pg.mkPen("#94A3B8", width=1, style=Qt.PenStyle.DashLine))
        self.plot.addItem(self.cursor)
        layout.addWidget(self.plot, 1)

    def set_result(self, result: SimulationResult) -> None:
        dense = result.sample_dense(400)
        ts = [s.t for s in dense]
        self.ke_curve.setData(ts, [s.kinetic_energy for s in dense])
        self.pe_curve.setData(ts, [s.potential_energy for s in dense])
        self.me_curve.setData(ts, [s.mechanical_energy for s in dense])
        self.dw_curve.setData(ts, [s.drag_work for s in dense])
        self.plot.enableAutoRange()

    def set_time(self, t: float) -> None:
        self.cursor.setValue(t)

    def clear_plots(self) -> None:
        for curve in (self.ke_curve, self.pe_curve, self.me_curve, self.dw_curve):
            curve.setData([], [])
        self.cursor.setValue(0.0)


class AtmospherePlotWidget(QWidget):
    """Plot of U.S. Standard Atmosphere 1976 air density rho(z) vs altitude."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        note = QLabel("U.S. Standard Atmosphere 1976 valid domain: 0 – 86,000 m geometric altitude (ρ = 0 above 86 km).")
        note.setObjectName("mutedNote")
        layout.addWidget(note)

        self.plot = pg.PlotWidget()
        _style_plot(self.plot, "Geometric altitude (z)", "m", "Air density (ρ)", "kg/m³")
        self.plot.addLegend(offset=(10, 10), labelTextColor="#CBD5E1")
        self.isa_curve = self.plot.plot([], [], pen=pg.mkPen("#38BDF8", width=2.5), name="ISA 1976 ρ(z)")
        self.const_curve = self.plot.plot([], [], pen=pg.mkPen("#64748B", width=1.8, style=Qt.PenStyle.DashLine), name="Constant 1.225 kg/m³")
        self.apex_line = pg.InfiniteLine(pos=0.0, angle=90, pen=pg.mkPen("#FACC15", width=1.5, style=Qt.PenStyle.DotLine))
        self.plot.addItem(self.apex_line)
        layout.addWidget(self.plot, 1)

    def update_profile(self, result: SimulationResult | None) -> None:
        top_alt = 15_000.0
        if result is not None:
            top_alt = min(ISA_MAX_GEOMETRIC_ALT_M, max(15_000.0, result.max_height * 1.25))
            self.apex_line.setValue(result.max_height)
            self.apex_line.setVisible(True)
        else:
            self.apex_line.setVisible(False)

        zs = np.linspace(0.0, top_alt, 300)
        rhos = [isa_atmosphere_state(float(z)).density_kg_m3 for z in zs]
        self.isa_curve.setData(zs, rhos)
        self.const_curve.setData([0.0, top_alt], [1.225, 1.225])
        self.plot.enableAutoRange()


class ComparisonSweepWidget(QWidget):
    """Side-by-side run comparison table and multi-run parameter sweep explorer."""

    def __init__(self, get_config_fn, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._get_config = get_config_fn

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Comparison Table
        comp_title = QLabel("RUN COMPARISON (ACTIVE VS PINNED VS VACUUM)")
        comp_title.setObjectName("sectionTitle")
        layout.addWidget(comp_title)

        self.comp_table = QTableWidget(0, 4)
        self.comp_table.setHorizontalHeaderLabels(["Metric", "Active Run", "Pinned Run", "Vacuum Ref"])
        self.comp_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.comp_table.verticalHeader().setVisible(False)
        self.comp_table.setMaximumHeight(230)
        layout.addWidget(self.comp_table)

        # Parameter Sweep controls
        sweep_title = QLabel("PARAMETER SWEEP")
        sweep_title.setObjectName("sectionTitle")
        layout.addWidget(sweep_title)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(8)
        self.param_combo = NoWheelComboBox()
        for key, (label, unit) in SWEEPABLE_PARAMETERS.items():
            display = f"{label} ({unit})" if unit else label
            self.param_combo.addItem(display, userData=key)

        self.start_spin = NoWheelDoubleSpinBox()
        self.start_spin.setRange(-10_000.0, 10_000.0)
        self.start_spin.setValue(15.0)
        self.start_spin.setPrefix("From ")

        self.stop_spin = NoWheelDoubleSpinBox()
        self.stop_spin.setRange(-10_000.0, 10_000.0)
        self.stop_spin.setValue(75.0)
        self.stop_spin.setPrefix("To ")

        self.steps_spin = NoWheelSpinBox()
        self.steps_spin.setRange(2, 25)
        self.steps_spin.setValue(7)
        self.steps_spin.setSuffix(" runs")

        self.run_sweep_btn = QPushButton("Run Sweep")
        self.run_sweep_btn.setObjectName("primaryButton")
        self.run_sweep_btn.clicked.connect(self._execute_sweep)

        ctrl_row.addWidget(self.param_combo, 2)
        ctrl_row.addWidget(self.start_spin, 1)
        ctrl_row.addWidget(self.stop_spin, 1)
        ctrl_row.addWidget(self.steps_spin, 1)
        ctrl_row.addWidget(self.run_sweep_btn, 1)
        layout.addLayout(ctrl_row)

        self.sweep_status = QLabel("Select a parameter range and click Run Sweep to compare multiple trajectories.")
        self.sweep_status.setObjectName("mutedNote")
        layout.addWidget(self.sweep_status)

        plots_row = QHBoxLayout()
        self.sweep_traj_plot = pg.PlotWidget()
        _style_plot(self.sweep_traj_plot, "Horizontal position (x)", "m", "Vertical position (y)", "m")
        self.sweep_traj_plot.addLegend(offset=(10, 10), labelTextColor="#CBD5E1")

        self.sweep_metric_plot = pg.PlotWidget()
        _style_plot(self.sweep_metric_plot, "Parameter value", "", "Range / Max Height", "m")
        self.sweep_metric_plot.addLegend(offset=(10, 10), labelTextColor="#CBD5E1")

        plots_row.addWidget(self.sweep_traj_plot, 1)
        plots_row.addWidget(self.sweep_metric_plot, 1)
        layout.addLayout(plots_row, 1)

    def update_comparison(
        self,
        active: SimulationResult | None,
        pinned: SimulationResult | None,
        ideal: SimulationResult | None,
    ) -> None:
        """Populate the side-by-side comparison table."""
        rows_spec = [
            ("Solver", lambda r: r.solver_used),
            ("Range (m)", lambda r: f"{r.range_x:.3f}"),
            ("Max Height (m)", lambda r: f"{r.max_height:.3f}"),
            ("Flight Time (s)", lambda r: f"{r.flight_time:.4f}"),
            ("Max Speed (m/s)", lambda r: f"{r.max_speed:.3f}"),
            ("Impact Speed (m/s)", lambda r: f"{r.impact_speed:.3f}"),
            ("ΔE_mech (J)", lambda r: f"{r.mechanical_energy_change:+.2f}"),
            ("Drag Work W_drag (J)", lambda r: f"{r.drag_work:+.2f}"),
        ]
        self.comp_table.setRowCount(len(rows_spec))
        for row_idx, (label, fmt) in enumerate(rows_spec):
            self.comp_table.setItem(row_idx, 0, QTableWidgetItem(label))
            for col_idx, res in enumerate((active, pinned, ideal), start=1):
                val = fmt(res) if res is not None else "—"
                self.comp_table.setItem(row_idx, col_idx, QTableWidgetItem(val))

    def _execute_sweep(self) -> None:
        cfg: SimulationConfig | None = self._get_config()
        if cfg is None:
            return
        param_key = self.param_combo.currentData()
        label, unit = SWEEPABLE_PARAMETERS[param_key]
        start = self.start_spin.value()
        stop = self.stop_spin.value()
        count = self.steps_spin.value()

        try:
            outcomes = run_parameter_sweep(cfg, param_key, start, stop, count)
        except ValueError as exc:
            self.sweep_status.setText(f"Sweep error: {exc}")
            return

        self.sweep_traj_plot.clear()
        self.sweep_metric_plot.clear()
        self.sweep_metric_plot.setLabel("bottom", label, units=unit)

        palette = ["#38BDF8", "#34D399", "#F59E0B", "#F87171", "#C084FC", "#FACC15", "#2DD4BF", "#FB923C"]
        p_vals: list[float] = []
        ranges: list[float] = []
        heights: list[float] = []
        failures = 0

        for idx, (val, res, _err) in enumerate(outcomes):
            if res is None:
                failures += 1
                continue
            p_vals.append(val)
            ranges.append(res.range_x)
            heights.append(res.max_height)
            dense = res.sample_dense(200)
            color = palette[idx % len(palette)]
            self.sweep_traj_plot.plot(
                [s.x for s in dense],
                [s.y for s in dense],
                pen=pg.mkPen(color, width=2),
                name=f"{val:g} {unit}".strip(),
            )

        if p_vals:
            self.sweep_metric_plot.plot(p_vals, ranges, pen=pg.mkPen("#38BDF8", width=2.5), symbol="o", name="Range (m)")
            self.sweep_metric_plot.plot(p_vals, heights, pen=pg.mkPen("#F59E0B", width=2.5), symbol="s", name="Max Height (m)")
        self.sweep_traj_plot.enableAutoRange()
        self.sweep_metric_plot.enableAutoRange()
        self.sweep_status.setText(f"Completed {len(p_vals)}/{count} valid runs ({failures} failed/skipped).")
