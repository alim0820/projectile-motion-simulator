"""Unit tests for JSON configuration validation, CSV export, and parameter sweeps."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from src.io_utils import (
    CONFIG_SCHEMA_VERSION,
    export_trajectory_csv,
    load_config_json,
    run_parameter_sweep,
    save_config_json,
)
from scripts.update_readme_downloads import build_download_table, expected_asset_filenames
from src.physics import (
    DragModel,
    SimulationConfig,
    SimulationResult,
    SolverMethod,
    TerminationStatus,
    run_simulation,
)


class TestIOAndSweeps(unittest.TestCase):
    """Verify experiment serialization, rich CSV export, and parameter sweeps."""

    def test_json_config_roundtrip_and_strict_validation(self) -> None:
        cfg = SimulationConfig(
            speed=65.0,
            angle_deg=38.5,
            launch_height=12.0,
            mass=0.25,
            diameter=0.08,
            drag_coeff=0.31,
            drag_model=DragModel.MORRISON_SPHERE,
            solver=SolverMethod.RK45,
            wind_x=-4.5,
            spin_rpm=1200.0,
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "experiment.json"
            save_config_json(path, cfg, name="Morrison Spin Test")
            loaded = load_config_json(path)
            self.assertEqual(loaded, cfg)

            # Reject wrong schema version
            bad_ver = json.loads(path.read_text(encoding="utf-8"))
            bad_ver["schema_version"] = CONFIG_SCHEMA_VERSION + 99
            bad_path = Path(tmp) / "bad_ver.json"
            bad_path.write_text(json.dumps(bad_ver), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config_json(bad_path)

            # Reject invalid physical value inside JSON
            bad_phys = json.loads(path.read_text(encoding="utf-8"))
            bad_phys["parameters"]["mass"] = -1.0
            bad_phys_path = Path(tmp) / "bad_phys.json"
            bad_phys_path.write_text(json.dumps(bad_phys), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config_json(bad_phys_path)

            # Reject malformed JSON syntax
            corrupt = Path(tmp) / "corrupt.json"
            corrupt.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config_json(corrupt)

    def test_csv_export_includes_metadata_units_and_energy(self) -> None:
        cfg = SimulationConfig(speed=35.0, angle_deg=45.0, air_resistance=True, solver=SolverMethod.RK45)
        res = run_simulation(cfg)

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "out.csv"
            export_trajectory_csv(csv_path, res)
            lines = csv_path.read_text(encoding="utf-8").splitlines()

            comment_lines = [ln for ln in lines if ln.startswith("#")]
            data_lines = [ln for ln in lines if not ln.startswith("#")]

            self.assertGreaterEqual(len(comment_lines), 8)
            self.assertTrue(any("solver: rk45" in ln for ln in comment_lines))
            self.assertTrue(any("W_drag=" in ln for ln in comment_lines))

            rows = list(csv.reader(data_lines))
            self.assertEqual(rows[0][0], "t (s)")
            self.assertIn("mechanical_energy (J)", rows[0])
            self.assertIn("drag_work (J)", rows[0])
            self.assertEqual(len(rows) - 1, len(res.times))

            # Refuse to export non-impact results
            incomplete = SimulationResult(config=cfg, status=TerminationStatus.MAX_STEPS_REACHED)
            with self.assertRaises(ValueError):
                export_trajectory_csv(csv_path, incomplete)

    def test_parameter_sweep_angle_and_error_handling(self) -> None:
        base = SimulationConfig(speed=30.0, angle_deg=45.0, air_resistance=False)
        outcomes = run_parameter_sweep(base, "angle_deg", 0.0, 60.0, 4)
        self.assertEqual(len(outcomes), 4)
        # 0 deg at y0=0 should cleanly record validation error instead of crashing sweep
        self.assertIsNone(outcomes[0][1])
        self.assertIsNotNone(outcomes[0][2])
        # Remaining angles succeed
        for _, res, err in outcomes[1:]:
            self.assertIsNone(err)
            self.assertIsNotNone(res)

    def test_release_download_table_reflects_available_assets(self) -> None:
        all_files = set(expected_asset_filenames())
        full_table = build_download_table("v1.1.0", available_assets=all_files)
        self.assertIn("ProjectileMotionStudio-windows-x64-setup.exe", full_table)
        self.assertNotIn("Unavailable", full_table)

        partial_files = {"ProjectileMotionStudio-windows-x64-portable.exe"}
        partial_table = build_download_table("v1.1.0", available_assets=partial_files)
        self.assertIn("ProjectileMotionStudio-windows-x64-portable.exe", partial_table)
        self.assertIn("Unavailable", partial_table)
        self.assertNotIn("ProjectileMotionStudio-macos-arm64.dmg", partial_table)


if __name__ == "__main__":
    unittest.main()
