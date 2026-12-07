"""Background QObject worker for non-blocking physics simulations."""

from __future__ import annotations

import threading
from dataclasses import replace

from PySide6.QtCore import QObject, Signal, Slot

from src.physics import (
    SimulationConfig,
    SimulationError,
    SimulationResult,
    SolverMethod,
    TerminationStatus,
    run_simulation,
)


class SimulationWorker(QObject):
    """Executes physics simulations in a dedicated QThread with cancellation support."""

    finished = Signal(int, object, object)          # run_id, result, ideal_result
    failed = Signal(int, str, str)                  # run_id, status_value, message
    cancelled = Signal(int)                         # run_id

    def __init__(
        self,
        run_id: int,
        config: SimulationConfig,
        include_ideal_reference: bool,
    ) -> None:
        super().__init__()
        self.run_id = run_id
        self.config = config
        self.include_ideal_reference = include_ideal_reference
        self._cancel_event = threading.Event()

    def request_cancel(self) -> None:
        """Signal the running ODE solver to abort cleanly."""
        self._cancel_event.set()

    def _is_cancelled(self) -> bool:
        return self._cancel_event.is_set()

    @Slot()
    def run(self) -> None:
        """Execute main simulation and optional vacuum reference on the worker thread."""
        try:
            result: SimulationResult = run_simulation(self.config, cancel_check=self._is_cancelled)
            if self._is_cancelled():
                self.cancelled.emit(self.run_id)
                return

            ideal_result: SimulationResult | None = None
            if self.include_ideal_reference and (self.config.air_resistance or self.config.altitude_gravity):
                ideal_cfg = replace(
                    self.config,
                    air_resistance=False,
                    altitude_gravity=False,
                    solver=SolverMethod.AUTO,
                )
                ideal_result = run_simulation(ideal_cfg, cancel_check=self._is_cancelled)

            if self._is_cancelled():
                self.cancelled.emit(self.run_id)
                return

            self.finished.emit(self.run_id, result, ideal_result)
        except SimulationError as exc:
            if exc.status == TerminationStatus.CANCELLED or self._is_cancelled():
                self.cancelled.emit(self.run_id)
            else:
                self.failed.emit(self.run_id, exc.status.value, exc.message)
        except Exception as exc:
            self.failed.emit(self.run_id, TerminationStatus.INTEGRATION_FAILED.value, f"Unexpected error: {exc}")
