# Records-Request Follow-Up Tracker

A small, human-in-the-loop prototype for a personal-injury law office. It finds medical and
billing records requests that are past their expected turnaround, drafts a follow-up message for
each, and puts every draft in front of a paralegal who must approve, edit, reject, or escalate it.
Every step is written to an append-only audit log.

**Course project:** CEN 4010 (Principles of Software Engineering), Florida Atlantic University.
**Architecture:** Case and Workflow Intelligence (canonical architecture #6).
**Synthetic data only.** This repository contains no real client, provider, or credential data.
It never sends email or connects to any real system.

## Workflow

```
requests.csv -> overdue detector -> drafter -> review queue (paralegal) -> audit log
```

- `tracker/store.py` loads and validates requests; bad rows are reported, never silently dropped.
- `tracker/detector.py` flags open requests past `date_sent + expected_turnaround_days`.
- `tracker/drafter.py` writes a draft from one record's fields only. A draft is checked against the
  record (request id, provider, and no numbers that are not in the record). An optional model function
  can be injected; if it fails or invents facts, the template draft is used instead.
- `tracker/review.py` applies approve / edit / reject / escalate. Only approve and edit mark a message
  as ready to send, and nothing is sent automatically.
- `tracker/audit.py` appends every flag, draft, and decision to `audit_log.jsonl`.

## Run it

Requires Python 3.10+ (standard library only for the app; `pytest` for tests).

```
python -m tracker.cli --today 2026-12-01
python -m pytest -q
```

Options: `--data PATH` (CSV of requests), `--log PATH` (audit log file), `--today YYYY-MM-DD`.

## Tests

`tests/test_tracker.py` covers normal, exception, and failure paths: overdue and within-threshold
requests, approve / edit / reject / escalate, bad input rows, model failure and empty output, invented
facts in a draft, and an end-to-end CLI run. Run `python -m pytest -q`.

## Status and limitations

- Prototype only; one workflow, command-line review interface.
- No stakeholder interview was possible, so workflow assumptions rest on published evidence.
- The model-assisted drafting hook exists but no real model is connected; drafts use the template.
- Synthetic data may not reflect real provider behavior.

## License

MIT. See `LICENSE`.
