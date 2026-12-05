"""Reusable UI widgets for the Projectile Motion Simulator."""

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
    QLabel,
    QToolButton,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from src.physics import SimulationResult, SimulationState


class NoWheelDoubleSpinBox(QDoubleSpinBox):
    """QDoubleSpinBox that ignores mouse wheel events so parent scroll areas scroll smoothly."""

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
    """
    Complete parameter input row featuring:
    - Label + '?' info badge (hover/click tooltip)
    - Per-field 'Reset to default' button
    - Wheel-safe numeric input with clear '-' and '+' stepper buttons
    """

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

        # Header row: Label + '?' badge + Reset button
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        lbl = QLabel(label)
        lbl.setObjectName("fieldLabel")
        header.addWidget(lbl)

        self.info_btn = InfoButton(tooltip)
        header.addWidget(self.info_btn)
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

        # Input row: SpinBox + '-' + '+' buttons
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
    """ComboBox field with '?' info badge and optional per-field reset button."""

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
    """Compact telemetry card displaying a labeled physical quantity and unit."""

    def __init__(self, title: str, value: str = "—", unit: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("metricCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(2)

        self.title = QLabel(title.upper())
        self.title.setObjectName("metricTitle")
        self.value = QLabel(value)
        self.value.setObjectName("metricValue")
        self.unit = QLabel(unit)
        self.unit.setObjectName("metricUnit")

        layout.addWidget(self.title)
        row = QHBoxLayout()
        row.setSpacing(5)
        row.addWidget(self.value)
        row.addWidget(self.unit)
        row.addStretch()
        layout.addLayout(row)

    def set_value(self, value: str) -> None:
        self.value.setText(value)


class TrajectoryPlotWidget(QFrame):
    """Interactive PyQtGraph panel for 2D trajectory, comparison path, and force vectors."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("panel")
        self._plot_scale: float = 10.0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel("TRAJECTORY")
        title.setObjectName("sectionTitle")
        header.addWidget(title)
        header.addStretch()

        self.aspect_checkbox = QCheckBox("Lock 1:1 Aspect")
        self.aspect_checkbox.setChecked(False)
        self.aspect_checkbox.toggled.connect(self._toggle_aspect)
        header.addWidget(self.aspect_checkbox)
        layout.addLayout(header)

        self.plot = pg.PlotWidget()
        self.plot.setBackground("#111827")
        self.plot.showGrid(x=True, y=True, alpha=0.22)
        self.plot.setLabel("bottom", "Horizontal position", units="m")
        self.plot.setLabel("left", "Vertical position", units="m")
        self.plot.getAxis("bottom").setTextPen("#9CA3AF")
        self.plot.getAxis("left").setTextPen("#9CA3AF")
        self.plot.getAxis("bottom").setPen("#475569")
        self.plot.getAxis("left").setPen("#475569")
        self.plot.setMenuEnabled(False)
        self.plot.setMouseEnabled(x=True, y=True)
        self.plot.setAspectLocked(False)
        self.plot.addLegend(offset=(10, 10), labelTextColor="#CBD5E1")
        layout.addWidget(self.plot, 1)

        self.ideal_curve = self.plot.plot(
            [],
            [],
            pen=pg.mkPen("#64748B", width=2, style=Qt.PenStyle.DashLine),
            name="Vacuum reference",
        )
        self.path_curve = self.plot.plot(
            [],
            [],
            pen=pg.mkPen("#38BDF8", width=3),
            name="Predicted path",
        )
        self.trail_curve = self.plot.plot(
            [],
            [],
            pen=pg.mkPen("#F59E0B", width=3),
            name="Elapsed trail",
        )
        self.ground_line = self.plot.plot(
            [],
            [],
            pen=pg.mkPen("#475569", width=1, style=Qt.PenStyle.DotLine),
        )
        self.velocity_line = self.plot.plot(
            [],
            [],
            pen=pg.mkPen("#34D399", width=2),
            name="Velocity vector",
        )
        self.accel_line = self.plot.plot(
            [],
            [],
            pen=pg.mkPen("#F87171", width=2),
            name="Acceleration vector",
        )
        self.projectile_dot = pg.ScatterPlotItem(
            size=14,
            brush=pg.mkBrush("#F8FAFC"),
            pen=pg.mkPen("#38BDF8", width=3),
        )
        self.plot.addItem(self.projectile_dot)

    def _toggle_aspect(self, checked: bool) -> None:
        self.plot.setAspectLocked(checked, ratio=1.0)

    def set_trajectories(
        self,
        result: SimulationResult,
        ideal_result: SimulationResult | None = None,
    ) -> None:
        """Render the full predicted path and optional vacuum reference curve."""
        self.path_curve.setData(result.xs, result.ys)

        if ideal_result is not None:
            self.ideal_curve.setData(ideal_result.xs, ideal_result.ys)
            all_x = result.xs + ideal_result.xs
            all_y = result.ys + ideal_result.ys
        else:
            self.ideal_curve.setData([], [])
            all_x = result.xs
            all_y = result.ys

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
        times_arr = np.asarray(result.times)
        mask = times_arr <= state.t
        xs_trail = np.append(np.asarray(result.xs)[mask], state.x)
        ys_trail = np.append(np.asarray(result.ys)[mask], state.y)
        self.trail_curve.setData(xs_trail, ys_trail)
        self.projectile_dot.setData([{"pos": (state.x, state.y)}])

        target_vec_len = self._plot_scale * 0.12
        v_mag = max(result.config.speed, state.speed, 1e-6)
        v_scale = target_vec_len / v_mag

        a_mag = max(result.config.gravity, math.hypot(state.ax, state.ay), 1e-6)
        a_scale = (self._plot_scale * 0.08) / a_mag

        self.velocity_line.setData(
            [state.x, state.x + state.vx * v_scale],
            [state.y, state.y + state.vy * v_scale],
        )
        self.accel_line.setData(
            [state.x, state.x + state.ax * a_scale],
            [state.y, state.y + state.ay * a_scale],
        )
