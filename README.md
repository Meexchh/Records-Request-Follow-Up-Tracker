# Records-Request Follow-Up Tracker

A small, human-in-the-loop prototype for a personal-injury law office. It finds medical and
billing records requests that are past their expected turnaround, drafts a follow-up message for
each one, and puts every draft in front of a paralegal who must approve, edit, reject, or escalate it.
Every flag, draft, and decision is written to an append-only audit log.

- **Course:** CEN 4010 (Principles of Software Engineering), Florida Atlantic University
- **Repository:** https://github.com/Meexchh/Records-Request-Follow-Up-Tracker
- **Report:** `docs/Solution-Design-Report-Final.pdf`
- **Data:** synthetic only. No real client, provider, or credential data is in this repository.
  The tool never sends email and never connects to any outside system.

## As-built architecture

![As-built architecture](docs/architecture.png)

| # | Module | Assignment 2 component | What it does |
|---|--------|------------------------|--------------|
| 1 | `data/requests.csv` | stands in for C1 form, C3 | Synthetic requests (12 rows) |
| 2 | `tracker/store.py` | C1, C3 (partly) | Loads and validates rows. A bad row is reported as a data error, never dropped silently |
| 3 | `tracker/detector.py` | C6 | Flags open requests past `date_sent + expected_turnaround_days`. Received and escalated requests are skipped |
| 4 | `tracker/pipeline.py` | none | Runs detect, draft, and queue. It never decides or sends |
| 5 | `tracker/drafter.py` | C4, C5 (partly) | Writes a template draft from one record's fields and checks it against the record. An optional model function can be passed in; if it fails or invents facts, the template draft is used |
| 6 | `tracker/review.py`, `tracker/cli.py` | C7 (partly) | The paralegal approves, edits, rejects, or escalates. Only approve and edit mark a message ready to send |
| 7 | `tracker/audit.py` | C9 (partly) | Appends every flag, draft, and decision to `audit_log.jsonl` |

Not in the prototype: a real AI model, a web interface, real email, a case-management connection,
and Assignment 2 components C2 (document intake) and C8 (attorney console).

## Coverage of the original requirements

This prototype is one slice of the design from Assignments 1 and 2, which used requirement IDs
FR-01 to FR-12 and NFR-01 to NFR-12. Result: **4 met, 10 partly met, 7 not built, 3 not measured or
not applicable.**

| Status | Requirements |
|--------|--------------|
| Met | FR-03 overdue by rule, FR-06 drafts and no sending, NFR-05 human authority, NFR-11 works with AI off |
| Partly met | FR-01, FR-02, FR-05, FR-07, FR-08, FR-11, FR-12, NFR-02, NFR-03, NFR-09 |
| Not built | FR-04 AI document matching, FR-09 lifecycle rules, FR-10 matter-scoped context, NFR-01 matter isolation, NFR-04 review labels, NFR-08 accuracy gate, NFR-12 configuration file |
| Not measured or not applicable | NFR-06 readability test, NFR-07 response time, NFR-10 availability |

The full table, with what the prototype does for each requirement and its test evidence, is in
`docs/Solution-Design-Report-Final.pdf` (Section 3).

## Setup

Requires Python 3.10 or newer. The app uses only the standard library. Tests need pytest.

```
git clone https://github.com/Meexchh/Records-Request-Follow-Up-Tracker.git
cd Records-Request-Follow-Up-Tracker
python -m pip install pytest
```

## Run

```
python -m tracker.cli --today 2026-12-01
```

At each draft, type `a` (approve), `e` (edit), `r` (reject), `s` (escalate), or `q` (quit).
Undecided requests stay unsent.

Options: `--data PATH` (CSV of requests), `--log PATH` (audit log file), `--today YYYY-MM-DD`.

## Test

```
python -m pytest -q
```

15 tests cover normal, exception, and failure paths: overdue and not-yet-due requests,
approve / edit / reject / escalate, bad input rows, model failure and empty output, invented
facts in a draft, and a full command-line run.

## Worked example 1: a normal case

With `--today 2026-12-01`, the tool flags 8 requests, most overdue first. The first is
REQ-001 (Riverside Orthopedics), sent 2026-10-01 with a 14-day turnaround, so it was due
2026-10-15 and is 47 days past due.

The tool shows this draft:

```
Subject: Follow-up on records request REQ-001

Dear Records Dept,

We are following up on our request REQ-001 for Medical records, sent on 2026-10-01 to
Riverside Orthopedics (synthetic). The expected turnaround was 14 days, and our records show
this request is now 47 days past due. Please let us know the status or send the records at
your earliest convenience.

Thank you.
```

The paralegal types `a`. The audit log gets this line, and the message is now ready to send:

```
{"ts": "...", "event": "decision", "request_id": "REQ-001", "action": "approve", "ready_to_send": true}
```

Requests that are already received (REQ-004), already escalated (REQ-011), or not yet due
(REQ-010, REQ-012) are not flagged.

## Worked example 2: provider failure

"Provider" can fail in two ways in this project. Both are handled.

**A. The AI model provider fails.** The drafter accepts an optional model function. If it raises an
error, the tool uses the template draft and logs why. No real model is connected in this
prototype, so this is shown with a stand-in function that fails on purpose:

```python
from tracker.drafter import make_draft

def model_down(request, days_overdue):
    raise ConnectionError("model service unavailable")

text, source, problems = make_draft(request, 47, model_down)
# source   -> "template-fallback"
# problems -> ["model error: model service unavailable"]
# text     -> the normal template draft, so the paralegal still gets a usable draft
```

If a model returns a draft that invents a fact (for example "a penalty of 500 dollars applies"),
the check rejects it and the template is used instead:

```
source   -> "template-fallback"
problems -> ["model draft rejected: draft contains numbers not in the record: ['500']"]
```

**B. A records provider never answers.** A request that stays open past its due date keeps being
flagged each time the tool runs, and the paralegal can choose `s` (escalate) when follow-ups are
not working. The decision is logged as not ready to send. The prototype does not change the CSV, so
the request stays flagged until its `status` in `data/requests.csv` is set to `escalated` (as REQ-011
already is):

```
{"ts": "...", "event": "decision", "request_id": "REQ-009", "action": "escalate", "ready_to_send": false}
```

## Data guidance

Use only synthetic or authorized data. Never commit real client, provider, or credential data or
API keys. `audit_log.jsonl` is in `.gitignore`.

## Known limitations

- Command-line interface only.
- No real AI model has been connected or evaluated; drafts come from the template.
- No stakeholder interview was possible, so workflow assumptions rest on published evidence.
- Tests run on synthetic data; no real user has tried the tool.
- The draft check catches missing ids or providers and numbers not in the record; it cannot catch every wrong statement.

## How this was built

I used Claude to propose the report structure, code, and tests. I revised the report structure, kept
the prototype, and did not use some of the proposed code. I ran the tests and the demo myself.

## License

MIT. See `LICENSE`.
