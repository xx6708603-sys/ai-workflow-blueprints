#!/usr/bin/env python3
"""Validate AI workflow blueprint JSON files.

Checks each blueprint for:
  * valid JSON syntax (reports line/column on failure)
  * required top-level fields and nested required fields
  * ``test_checklist`` containing exactly 5 cases
  * ``ai_step.examples`` containing exactly 2 examples (when an AI step exists)
  * ``nodes`` steps numbered consecutively starting at 1
  * consistency between ``ai_step`` and the ``ai`` flags on nodes

Usage:
    python3 validate.py [PATH ...]

With no arguments, every ``*.json`` file under ``blueprints/`` (relative to
this script) is validated. Arguments may be individual files or directories.

Exit codes:
    0  every checked file passed
    1  at least one file failed validation
    2  usage error (e.g. a path does not exist, or no files found)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REQUIRED_TOP_LEVEL = (
    "name",
    "description",
    "trigger",
    "nodes",
    "ai_step",
    "data_contract",
    "failure_plan",
    "test_checklist",
    "cost_notes",
)
REQUIRED_TRIGGER_FIELDS = ("tool", "event", "filters")
REQUIRED_NODE_FIELDS = ("step", "tool", "module", "does", "settings", "ai")
REQUIRED_CONTRACT_FIELDS = ("field", "type", "example")
REQUIRED_FAILURE_FIELDS = ("retries", "dead_letter", "human_review")
REQUIRED_TEST_FIELDS = ("case", "input", "expected")
REQUIRED_AI_FIELDS = ("prompt", "output_schema", "examples")
REQUIRED_EXAMPLE_FIELDS = ("input", "output")

EXPECTED_TEST_CASES = 5
EXPECTED_AI_EXAMPLES = 2


def _check_required_fields(obj: dict, fields: tuple[str, ...], label: str) -> list[str]:
    """Return an error for every field in ``fields`` missing from ``obj``.

    Args:
        obj: Mapping to inspect.
        fields: Field names that must be present.
        label: Human-readable location used in error messages.

    Returns:
        A list of error strings (empty when all fields are present).
    """
    return [f"{label}: missing required field '{field}'" for field in fields if field not in obj]


def validate_blueprint(data: object) -> list[str]:
    """Validate one parsed blueprint object.

    Args:
        data: The object produced by ``json.load`` for a blueprint file.

    Returns:
        A list of human-readable error strings. An empty list means the
        blueprint is valid.
    """
    errors: list[str] = []

    if not isinstance(data, dict):
        return ["top-level value must be a JSON object"]

    errors.extend(_check_required_fields(data, REQUIRED_TOP_LEVEL, "blueprint"))
    if errors:
        # Further structural checks would be noise until the shape exists.
        return errors

    # --- scalar fields -------------------------------------------------
    for field in ("name", "description", "cost_notes"):
        if not isinstance(data[field], str) or not data[field].strip():
            errors.append(f"blueprint: '{field}' must be a non-empty string")

    # --- trigger -------------------------------------------------------
    trigger = data["trigger"]
    if not isinstance(trigger, dict):
        errors.append("trigger: must be an object")
    else:
        errors.extend(_check_required_fields(trigger, REQUIRED_TRIGGER_FIELDS, "trigger"))
        if "filters" in trigger and not isinstance(trigger["filters"], list):
            errors.append("trigger: 'filters' must be a list")

    # --- nodes ---------------------------------------------------------
    nodes = data["nodes"]
    ai_node_count = 0
    if not isinstance(nodes, list) or not nodes:
        errors.append("nodes: must be a non-empty list")
        nodes = []
    for index, node in enumerate(nodes):
        label = f"nodes[{index}]"
        if not isinstance(node, dict):
            errors.append(f"{label}: must be an object")
            continue
        errors.extend(_check_required_fields(node, REQUIRED_NODE_FIELDS, label))
        if "ai" in node:
            if not isinstance(node["ai"], bool):
                errors.append(f"{label}: 'ai' must be a boolean")
            elif node["ai"]:
                ai_node_count += 1
    if nodes and all(isinstance(n, dict) and isinstance(n.get("step"), int) for n in nodes):
        steps = [n["step"] for n in nodes]
        expected = list(range(1, len(nodes) + 1))
        if steps != expected:
            errors.append(
                f"nodes: steps must be consecutive starting at 1 (expected {expected}, got {steps})"
            )

    # --- ai_step -------------------------------------------------------
    ai_step = data["ai_step"]
    if ai_step is not None:
        if not isinstance(ai_step, dict):
            errors.append("ai_step: must be an object or null")
        else:
            errors.extend(_check_required_fields(ai_step, REQUIRED_AI_FIELDS, "ai_step"))
            if "prompt" in ai_step and (
                not isinstance(ai_step["prompt"], str) or not ai_step["prompt"].strip()
            ):
                errors.append("ai_step: 'prompt' must be a non-empty string")
            examples = ai_step.get("examples")
            if not isinstance(examples, list):
                errors.append("ai_step: 'examples' must be a list")
            else:
                if len(examples) != EXPECTED_AI_EXAMPLES:
                    errors.append(
                        f"ai_step: 'examples' must contain exactly {EXPECTED_AI_EXAMPLES} "
                        f"items (got {len(examples)})"
                    )
                for index, example in enumerate(examples):
                    label = f"ai_step.examples[{index}]"
                    if not isinstance(example, dict):
                        errors.append(f"{label}: must be an object")
                    else:
                        errors.extend(
                            _check_required_fields(example, REQUIRED_EXAMPLE_FIELDS, label)
                        )
            if ai_node_count == 0:
                errors.append("ai_step: present but no node is marked with ai=true")
    elif ai_node_count > 0:
        errors.append("ai_step: is null but at least one node is marked with ai=true")

    # --- data contract -------------------------------------------------
    contract = data["data_contract"]
    if not isinstance(contract, list) or not contract:
        errors.append("data_contract: must be a non-empty list")
    else:
        for index, entry in enumerate(contract):
            label = f"data_contract[{index}]"
            if not isinstance(entry, dict):
                errors.append(f"{label}: must be an object")
            else:
                errors.extend(_check_required_fields(entry, REQUIRED_CONTRACT_FIELDS, label))

    # --- failure plan --------------------------------------------------
    failure = data["failure_plan"]
    if not isinstance(failure, dict):
        errors.append("failure_plan: must be an object")
    else:
        errors.extend(_check_required_fields(failure, REQUIRED_FAILURE_FIELDS, "failure_plan"))

    # --- test checklist ------------------------------------------------
    checklist = data["test_checklist"]
    if not isinstance(checklist, list):
        errors.append("test_checklist: must be a list")
    else:
        if len(checklist) != EXPECTED_TEST_CASES:
            errors.append(
                f"test_checklist: must contain exactly {EXPECTED_TEST_CASES} cases "
                f"(got {len(checklist)})"
            )
        for index, case in enumerate(checklist):
            label = f"test_checklist[{index}]"
            if not isinstance(case, dict):
                errors.append(f"{label}: must be an object")
            else:
                errors.extend(_check_required_fields(case, REQUIRED_TEST_FIELDS, label))

    return errors


def validate_file(path: Path) -> list[str]:
    """Validate a single blueprint file on disk.

    Args:
        path: Path to a ``.json`` blueprint file.

    Returns:
        A list of error strings; empty when the file passes. JSON syntax
        errors include the file name plus line and column information.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return [f"{path.name}: file not found"]
    except OSError as exc:
        return [f"{path.name}: could not read file ({exc.strerror or exc})"]
    except UnicodeDecodeError as exc:
        return [f"{path.name}: file is not valid UTF-8 ({exc})"]

    if not text.strip():
        return [f"{path.name}: file is empty"]

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return [
            f"{path.name}: invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ]

    return validate_blueprint(data)


def collect_files(paths: list[Path]) -> tuple[list[Path], list[str]]:
    """Expand file/directory arguments into a sorted list of JSON files.

    Args:
        paths: Paths supplied on the command line (files or directories).

    Returns:
        A tuple ``(files, errors)`` where ``files`` holds the JSON files to
        validate and ``errors`` describes any path that does not exist.
    """
    files: list[Path] = []
    errors: list[str] = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(path.glob("*.json")))
        elif path.is_file():
            files.append(path)
        else:
            errors.append(f"{path}: path does not exist")
    return files, errors


def main(argv: list[str] | None = None) -> int:
    """Run the validator CLI.

    Args:
        argv: Optional argument list (defaults to ``sys.argv[1:]``).

    Returns:
        Process exit code: 0 when all files pass, 1 when any file fails,
        2 on usage errors.
    """
    parser = argparse.ArgumentParser(
        prog="validate.py",
        description=(
            "Validate AI workflow blueprint JSON files: required fields, "
            "exactly 5 test cases, exactly 2 AI examples, consecutive node steps."
        ),
        epilog=(
            "Examples:\n"
            "  python3 validate.py                  # validate blueprints/\n"
            "  python3 validate.py blueprints/      # validate a directory\n"
            "  python3 validate.py blueprints/01-lead-capture-crm.json\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="Blueprint JSON files or directories to validate "
        "(default: the blueprints/ directory next to this script).",
    )
    args = parser.parse_args(argv)

    targets = args.paths or [Path(__file__).resolve().parent / "blueprints"]
    files, errors = collect_files(targets)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 2
    if not files:
        print("ERROR: no JSON files found to validate", file=sys.stderr)
        return 2

    failed = 0
    for path in files:
        file_errors = validate_file(path)
        if file_errors:
            failed += 1
            print(f"FAIL {path.name}")
            for error in file_errors:
                print(f"  - {error}")
        else:
            print(f"PASS {path.name}")

    print(f"\n{len(files) - failed}/{len(files)} blueprints passed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
