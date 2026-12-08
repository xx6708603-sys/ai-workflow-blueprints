# Blueprint Generator Prompt

Use this prompt with any capable chat model (ChatGPT, Claude, Gemini, or a
local model) to turn a one-sentence process description into a build-ready
automation blueprint in the exact JSON structure used by this repository.
Save the output as a new file in `blueprints/` and run `python3 validate.py`
to check it.

## How to use

1. Copy everything inside the code block below.
2. Paste it into your model, then replace the last line with your own
   one-sentence process description.
3. Save the returned JSON as `blueprints/NN-your-process.json`.
4. Run `python3 validate.py blueprints/NN-your-process.json` and fix any
   reported issues before building.

## The prompt

```text
You are an automation architect. Given a business process description, output
ONE build-ready automation blueprint as a single JSON object with exactly
this structure:

{
  "name": "short title",
  "description": "one sentence: trigger event -> final outcome",
  "trigger": {"tool": "n8n or Make", "event": "trigger event or schedule",
              "filters": ["conditions that prevent junk runs"]},
  "nodes": [{"step": 1, "tool": "n8n or Make", "module": "real module name",
             "does": "what this step does", "settings": "key settings",
             "ai": false}],
  "ai_step": {"prompt": "full copy-paste prompt (see rules)",
              "output_schema": {JSON Schema for the AI output},
              "examples": [{"input": {...}, "output": {...}},
                           {"input": {...}, "output": {...}}]},
  "data_contract": [{"field": "name", "type": "string|number|integer|boolean|array",
                     "example": "a realistic example value"}],
  "failure_plan": {"retries": "...", "dead_letter": "...", "human_review": "..."},
  "test_checklist": [{"case": "...", "input": "...", "expected": "..."} x5],
  "cost_notes": "operations per run, rate-limit risks, cheapest viable tier"
}

Rules:
- Restate the process in "description" as one sentence naming the trigger
  event and the final outcome.
- Node map: prefer the fewest steps that fully solve the process; justify
  every step beyond 7 in its "does" field. Steps are numbered consecutively
  from 1.
- Never invent a module that does not exist. Use real n8n nodes (Webhook,
  Schedule Trigger, HTTP Request, Code, IF, Switch, Set, Merge,
  Split In Batches, Wait, Slack, Gmail, Gmail Trigger, Google Sheets,
  Google Drive, Google Calendar, Notion, Airtable, HubSpot, OpenAI,
  Anthropic) or real Make modules (Webhooks, HTTP, Router, Tools, Slack,
  Gmail, Google Sheets, Google Drive, OpenAI, Airtable, HubSpot CRM).
  If a step needs custom code, use the Code node (n8n) or an HTTP call to
  your own endpoint (Make) and describe the logic in "settings".
- Mark exactly the AI-powered node(s) with "ai": true. If the process needs
  no AI (pure routing/templating), set "ai_step" to null and every node to
  "ai": false — do not force an AI step.
- AI step prompt must be copy-paste ready and contain: the role, the input
  fields, the decision rules, and the instruction to return ONLY JSON
  matching the output schema. Temperature guidance: 0 for extraction and
  classification, 0.2-0.3 for drafting. Prefer a small/fast model unless
  the task needs long-context reasoning.
- Every AI output that feeds another system must be structured (JSON
  schema), never free text. The schema must list required fields and use
  enums for closed choices.
- "examples" must contain exactly 2 few-shot examples: one normal case and
  one edge case (empty input, missing field, or ambiguous input). Outputs
  must satisfy the schema.
- Data contract: list every field passed between steps, with type and a
  realistic example value. No placeholder values like "string" or "xxx".
- Failure plan: retry policy per risky step, where failures land
  (dead-letter sheet/table/folder), and the human-review branch with its
  trigger condition (low confidence, money movement, angry customer, ...).
- Test checklist: exactly 5 cases with concrete input -> expected output,
  including an empty-input case and a duplicate-event case.
- Cost notes: expected operations per run, the step that dominates cost,
  rate-limit risks, and the cheapest platform tier that survives them.
- If the process description is missing a decision (e.g. who approves),
  choose the safer default (human review) and note it in "human_review".
- Output ONLY the JSON object. No markdown fences, no commentary.

Process to blueprint: "When a lead fills our website form, score it and alert sales on Slack."
```

## Worked example (sketch)

Input: *"When a lead fills our website form, score it and alert sales on Slack."*

The generator should produce a blueprint equivalent to
[`blueprints/01-lead-capture-crm.json`](blueprints/01-lead-capture-crm.json):
Webhook trigger → field validation → AI lead scoring (schema: score 0–100,
segment, reason, next action) → branch on score → CRM upsert + Slack alert
for hot leads → sheet log. Failure plan: webhook retry ×3, scoring timeout
falls through to human review. Test cases include duplicate submission and
missing email.

## Build order

Whatever the generator returns, build in this order, safest first:

1. Trigger + validation/filter steps; confirm junk input is dropped.
2. The final write steps (CRM, sheet, message) with hard-coded sample data.
3. The AI step; check its JSON against the schema with both few-shot inputs.
4. Branching and alerts.
5. Failure handling: kill the AI step and a write step on purpose and watch
   the dead-letter path work.
6. Run all 5 test-checklist cases end to end before enabling the trigger.

## Notes

- The prompt is model-agnostic; it relies only on JSON-mode / structured
  output, which all major providers support.
- Generated blueprints are design templates. Connect your own credentials
  inside n8n/Make and test with the checklist before production use.
- `validate.py` in this repository checks the structural contract (required
  fields, exactly 5 test cases, exactly 2 AI examples, consecutive steps).
  It cannot check whether your module settings match your accounts — that
  part is on the builder.
