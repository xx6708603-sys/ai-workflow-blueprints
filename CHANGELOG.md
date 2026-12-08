# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-08

### Added

- 12 workflow blueprints in `blueprints/` covering lead capture, invoicing,
  support triage, meeting notes, email logging, form alerts, document
  summaries, social listening, fulfillment notices, review monitoring,
  appointment reminders, and weekly reports.
- Copy-paste AI prompts with JSON output schemas and two few-shot examples
  in the 10 blueprints that include an AI step.
- `validate.py` structural validator (required fields, exactly 5 test
  cases, exactly 2 AI examples, consecutive node steps) with per-file
  PASS/FAIL output and line/column reporting for JSON syntax errors.
- `generator-prompt.md` for generating new blueprints in the same format.
- Unit tests covering shipped blueprints, defect detection, and CLI
  exit codes.
