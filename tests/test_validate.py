"""Tests for validate.py against the shipped blueprints and bad inputs."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import validate  # noqa: E402

BLUEPRINTS_DIR = REPO_ROOT / "blueprints"
EXPECTED_FILES = [
    "01-lead-capture-crm.json",
    "02-invoice-accounting.json",
    "03-support-ticket-triage.json",
    "04-meeting-notes-tasks.json",
    "05-email-to-spreadsheet.json",
    "06-form-slack-alert.json",
    "07-document-summary.json",
    "08-social-listening-digest.json",
    "09-order-fulfillment-notice.json",
    "10-review-monitoring.json",
    "11-appointment-reminders.json",
    "12-weekly-report.json",
]


def load_blueprint(name: str) -> dict:
    """Load one shipped blueprint as a dict."""
    return json.loads((BLUEPRINTS_DIR / name).read_text(encoding="utf-8"))


class ShippedBlueprintsTest(unittest.TestCase):
    """The 12 shipped blueprints must all pass validation."""

    def test_all_twelve_blueprints_exist(self) -> None:
        for name in EXPECTED_FILES:
            self.assertTrue((BLUEPRINTS_DIR / name).is_file(), f"missing {name}")

    def test_all_twelve_blueprints_pass(self) -> None:
        for name in EXPECTED_FILES:
            with self.subTest(blueprint=name):
                self.assertEqual(validate.validate_file(BLUEPRINTS_DIR / name), [])

    def test_at_least_eight_blueprints_have_ai_step(self) -> None:
        with_ai = [n for n in EXPECTED_FILES if load_blueprint(n)["ai_step"] is not None]
        self.assertGreaterEqual(len(with_ai), 8)

    def test_cli_all_pass_exit_zero(self) -> None:
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "validate.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("12/12 blueprints passed.", result.stdout)
        for name in EXPECTED_FILES:
            self.assertIn(f"PASS {name}", result.stdout)


class BadBlueprintTest(unittest.TestCase):
    """Each class of defect must be detected with a useful message."""

    def setUp(self) -> None:
        self.good = load_blueprint("01-lead-capture-crm.json")

    def test_missing_top_level_field_detected(self) -> None:
        bad = copy.deepcopy(self.good)
        del bad["failure_plan"]
        errors = validate.validate_blueprint(bad)
        self.assertTrue(any("failure_plan" in e for e in errors), errors)

    def test_missing_node_field_detected(self) -> None:
        bad = copy.deepcopy(self.good)
        del bad["nodes"][0]["module"]
        errors = validate.validate_blueprint(bad)
        self.assertTrue(any("module" in e for e in errors), errors)

    def test_test_checklist_wrong_count_detected(self) -> None:
        for count in (4, 6):
            bad = copy.deepcopy(self.good)
            bad["test_checklist"] = (bad["test_checklist"] * 2)[:count]
            errors = validate.validate_blueprint(bad)
            self.assertTrue(
                any("test_checklist" in e and "exactly 5" in e for e in errors),
                f"count={count}: {errors}",
            )

    def test_ai_examples_wrong_count_detected(self) -> None:
        for count in (1, 3):
            bad = copy.deepcopy(self.good)
            bad["ai_step"]["examples"] = (bad["ai_step"]["examples"] * 2)[:count]
            errors = validate.validate_blueprint(bad)
            self.assertTrue(
                any("examples" in e and "exactly 2" in e for e in errors),
                f"count={count}: {errors}",
            )

    def test_node_step_jump_detected(self) -> None:
        bad = copy.deepcopy(self.good)
        bad["nodes"][2]["step"] = 99
        errors = validate.validate_blueprint(bad)
        self.assertTrue(any("consecutive" in e for e in errors), errors)

    def test_node_steps_not_starting_at_one_detected(self) -> None:
        bad = copy.deepcopy(self.good)
        for node in bad["nodes"]:
            node["step"] += 1
        errors = validate.validate_blueprint(bad)
        self.assertTrue(any("consecutive" in e for e in errors), errors)

    def test_null_ai_step_not_false_positive(self) -> None:
        """Blueprints without an AI step (06, 11) must pass cleanly."""
        for name in ("06-form-slack-alert.json", "11-appointment-reminders.json"):
            data = load_blueprint(name)
            self.assertIsNone(data["ai_step"])
            self.assertEqual(validate.validate_blueprint(data), [], name)

    def test_null_ai_step_with_ai_node_detected(self) -> None:
        bad = copy.deepcopy(self.good)
        bad["ai_step"] = None  # nodes still contain ai=true
        errors = validate.validate_blueprint(bad)
        self.assertTrue(any("ai_step" in e for e in errors), errors)

    def test_ai_step_without_ai_node_detected(self) -> None:
        bad = copy.deepcopy(self.good)
        for node in bad["nodes"]:
            node["ai"] = False
        errors = validate.validate_blueprint(bad)
        self.assertTrue(any("ai=true" in e for e in errors), errors)

    def test_empty_name_detected(self) -> None:
        bad = copy.deepcopy(self.good)
        bad["name"] = "   "
        errors = validate.validate_blueprint(bad)
        self.assertTrue(any("name" in e for e in errors), errors)

    def test_non_object_top_level_detected(self) -> None:
        self.assertTrue(validate.validate_blueprint([1, 2, 3]))


class FileHandlingTest(unittest.TestCase):
    """File-level failures must be reported, not raised."""

    def test_json_syntax_error_reports_line_and_column(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.json"
            path.write_text('{\n  "name": "x",\n  bad json here\n}\n', encoding="utf-8")
            errors = validate.validate_file(path)
        self.assertEqual(len(errors), 1)
        self.assertIn("broken.json", errors[0])
        self.assertIn("line 3", errors[0])
        self.assertIn("column", errors[0])

    def test_empty_file_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.json"
            path.write_text("   \n", encoding="utf-8")
            errors = validate.validate_file(path)
        self.assertTrue(any("empty" in e for e in errors), errors)

    def test_missing_file_reported(self) -> None:
        errors = validate.validate_file(Path("/nonexistent/nope.json"))
        self.assertTrue(any("not found" in e for e in errors), errors)

    def test_cli_bad_file_exit_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text('{"name": "only"}', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "validate.py"), str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL bad.json", result.stdout)

    def test_cli_missing_path_exit_two(self) -> None:
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "validate.py"), "/nonexistent/dir"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("does not exist", result.stderr)

    def test_cli_help_works(self) -> None:
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "validate.py"), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Validate AI workflow blueprint", result.stdout)


if __name__ == "__main__":
    unittest.main()
