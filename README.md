# AI Workflow Blueprints

Build-ready n8n / Make automation blueprints for the 12 most-requested business workflows — each with a node map, a copy-paste AI prompt, a data contract, a failure plan, and a 5-case test checklist.

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-none-brightgreen.svg)
![Blueprints](https://img.shields.io/badge/Blueprints-12-informational.svg)
![Tests](https://img.shields.io/badge/Tests-21%20passing-brightgreen.svg)

## Highlights

- **12 complete blueprints** in a uniform JSON structure — trigger, ordered nodes with real n8n/Make module names, data contract, failure plan, cost notes.
- **10 blueprints include an AI step** with a copy-paste prompt (role, input fields, decision rules), a JSON output schema, and two few-shot examples (one normal, one edge case). The other 2 are deliberately rule-based.
- **A validator** (`validate.py`, zero dependencies) checks every blueprint: required fields, exactly 5 test cases, exactly 2 AI examples, consecutive node steps — with line/column reporting for JSON syntax errors.
- **A generator prompt** (`generator-prompt.md`) that produces new blueprints in the same format from a one-sentence process description.

## Install / Quick start

No installation and no dependencies — Python 3.12 standard library only.

```bash
git clone <this-repo>
cd ai-workflow-blueprints
python3 validate.py
```

## Usage

Validate all shipped blueprints (actual output):

```text
$ python3 validate.py
PASS 01-lead-capture-crm.json
PASS 02-invoice-accounting.json
PASS 03-support-ticket-triage.json
PASS 04-meeting-notes-tasks.json
PASS 05-email-to-spreadsheet.json
PASS 06-form-slack-alert.json
PASS 07-document-summary.json
PASS 08-social-listening-digest.json
PASS 09-order-fulfillment-notice.json
PASS 10-review-monitoring.json
PASS 11-appointment-reminders.json
PASS 12-weekly-report.json

12/12 blueprints passed.
```

Validate a single file or a directory, and use the exit code in scripts or CI:

```bash
python3 validate.py blueprints/01-lead-capture-crm.json   # one file
python3 validate.py blueprints/                          # a directory
python3 validate.py --help                               # full help
```

Exit codes: `0` all files passed, `1` at least one file failed, `2` usage error (missing path, no files found). A failing file prints each problem, e.g. `test_checklist: must contain exactly 5 cases (got 4)`.

Run the test suite:

```bash
python3 -m unittest discover -s tests -v
```

### Building a blueprint in n8n or Make

1. Pick a blueprint and read its `trigger` and `nodes` top to bottom.
2. In n8n, add the trigger node first (e.g. Webhook, Gmail Trigger, Schedule Trigger), then add each listed node in step order and copy the `settings` notes into the node's parameters. In Make, create a scenario with the listed trigger module (e.g. Webhooks > Custom webhook, Gmail > Watch emails), then add each module in order; use Router where the blueprint says Switch/Router.
3. Connect your own credentials for each service (Slack, Gmail, Sheets, your CRM, your AI provider) — blueprints name the service and operation, never a specific account.
4. For the AI step, paste `ai_step.prompt` into the OpenAI/Anthropic node, enable JSON response format, and test it with both `ai_step.examples` inputs before wiring downstream steps.
5. Build in this order, safest first: trigger + filters → final write steps with sample data → AI step → branching/alerts → failure handling.
6. Run all 5 `test_checklist` cases end to end. Only then enable the trigger for real traffic.

To create a new blueprint, follow `generator-prompt.md`, save the JSON under `blueprints/`, and run `python3 validate.py` on it.

## Blueprint catalog

| # | Blueprint | What it does | AI step |
|---|---|---|---|
| 01 | [lead-capture-crm](blueprints/01-lead-capture-crm.json) | Score website leads, upsert to CRM, alert sales on hot leads | Lead scoring |
| 02 | [invoice-accounting](blueprints/02-invoice-accounting.json) | Extract invoice PDFs from email into draft accounting entries | Field extraction |
| 03 | [support-ticket-triage](blueprints/03-support-ticket-triage.json) | Classify tickets, assign owners, draft first replies | Classification + draft |
| 04 | [meeting-notes-tasks](blueprints/04-meeting-notes-tasks.json) | Turn transcripts into owned tasks and a team summary | Action-item extraction |
| 05 | [email-to-spreadsheet](blueprints/05-email-to-spreadsheet.json) | Parse order emails into deduplicated spreadsheet rows | Order parsing |
| 06 | [form-slack-alert](blueprints/06-form-slack-alert.json) | Post form submissions to Slack with spam filtering | — (rule-based) |
| 07 | [document-summary](blueprints/07-document-summary.json) | Summarize dropped documents into structured Notion briefs | Summarization |
| 08 | [social-listening-digest](blueprints/08-social-listening-digest.json) | Cluster daily brand mentions into a themed digest | Theme clustering |
| 09 | [order-fulfillment-notice](blueprints/09-order-fulfillment-notice.json) | Send localized shipping emails with tracking links | Email drafting |
| 10 | [review-monitoring](blueprints/10-review-monitoring.json) | Classify reviews, draft replies, escalate unhappy customers | Sentiment + draft |
| 11 | [appointment-reminders](blueprints/11-appointment-reminders.json) | Send 24h/2h reminders and handle confirm/cancel | — (rule-based) |
| 12 | [weekly-report](blueprints/12-weekly-report.json) | Assemble the Monday metrics report and narrative | Report writing |

Each blueprint follows the same structure: `name`, `description`, `trigger`, `nodes`, `ai_step` (or `null`), `data_contract`, `failure_plan`, `test_checklist` (5 cases), `cost_notes`.

## Limitations

- Blueprints are **design templates, not importable workflow files**. You build the workflow in your own n8n/Make account, connect your own credentials, and test with the included checklist before production use.
- Module names reflect n8n and Make as of writing; platforms rename nodes over time (for example, AI nodes evolve quickly). If a node name differs in your version, use the equivalent node for the same operation.
- AI prompts are written for JSON-mode chat models and should be re-tested when you change models; the two few-shot examples per blueprint are a starting point, not a guarantee of output quality on your data.
- Cost notes are estimates in platform operations and tokens, not quotes; your volume, plan, and provider pricing decide the real cost.
- The validator checks structure, not semantics: it cannot tell whether your CRM field mapping or Slack channel choice is right for your team.

## Roadmap

- Importable n8n workflow JSON exports for the most-used blueprints
- Zapier variants of the node maps
- Additional blueprints: onboarding sequences, churn-risk alerts, content repurposing
- A `--strict` validator mode that also checks AI examples against their output schemas
- Per-blueprint build walkthroughs with screenshots

## License

[MIT](LICENSE) © 2026 Di Shao
