import os, sys, tempfile
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tracker.audit import AuditLog
from tracker.cli import main as cli_main
from tracker.detector import find_overdue
from tracker.drafter import check_draft, make_draft, template_draft
from tracker.pipeline import build_queue
from tracker.review import QueueItem, decide
from tracker.store import ValidationError, load_requests, parse_row

TODAY = date(2026, 12, 1)
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "requests.csv")


def load():
    reqs, errors = load_requests(DATA)
    assert errors == []
    return reqs


def audit(tmp_path):
    return AuditLog(str(tmp_path / "log.jsonl"))


# --- Normal paths ---
def test_overdue_request_is_flagged():
    ids = [r.request_id for r in find_overdue(load(), TODAY)]
    assert "REQ-001" in ids and len(ids) == 8


def test_request_within_threshold_not_flagged():
    ids = [r.request_id for r in find_overdue(load(), TODAY)]
    assert "REQ-010" not in ids and "REQ-012" not in ids


def test_received_and_escalated_never_flagged():
    ids = [r.request_id for r in find_overdue(load(), TODAY)]
    assert "REQ-004" not in ids and "REQ-011" not in ids


def test_queue_sorted_most_overdue_first():
    flagged = find_overdue(load(), TODAY)
    assert flagged[0].request_id == "REQ-001"


def test_approve_marks_ready_and_logs(tmp_path):
    a = audit(tmp_path)
    item = build_queue(load(), TODAY, a)[0]
    decide(item, "approve", a)
    assert item.final_text == item.draft
    assert a.read()[-1]["event"] == "decision" and a.read()[-1]["ready_to_send"] is True


# --- Exception paths ---
def test_edit_and_reject_logged(tmp_path):
    a = audit(tmp_path)
    q = build_queue(load(), TODAY, a)
    decide(q[0], "edit", a, "Custom text")
    decide(q[1], "reject", a)
    assert q[0].final_text == "Custom text"
    assert q[1].final_text is None
    decisions = [e for e in a.read() if e["event"] == "decision"]
    assert [d["action"] for d in decisions] == ["edit", "reject"]


def test_escalate_sends_nothing(tmp_path):
    a = audit(tmp_path)
    item = build_queue(load(), TODAY, a)[0]
    decide(item, "escalate", a)
    assert item.final_text is None and a.read()[-1]["ready_to_send"] is False


def test_empty_edit_rejected(tmp_path):
    a = audit(tmp_path)
    item = build_queue(load(), TODAY, a)[0]
    try:
        decide(item, "edit", a, "   ")
        assert False, "should have raised"
    except ValueError:
        pass
    assert item.decision is None


def test_missing_provider_reported_not_dropped(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("request_id,matter_ref,provider,record_type,date_sent,expected_turnaround_days,status,contact_name\n"
                 "REQ-X,M,,Medical,2026-10-01,14,open,Records\n"
                 "REQ-Y,M,Good Provider (synthetic),Medical,2026-10-01,14,open,Records\n")
    reqs, errors = load_requests(str(p))
    assert len(reqs) == 1 and len(errors) == 1 and "provider" in errors[0]


def test_bad_date_and_status_rejected():
    base = {"request_id": "R", "provider": "P", "date_sent": "2026-10-01",
            "expected_turnaround_days": "14", "status": "open"}
    for bad in ({"date_sent": "10/01/2026"}, {"status": "pending"}, {"expected_turnaround_days": "-3"}):
        try:
            parse_row({**base, **bad})
            assert False, bad
        except ValidationError:
            pass


# --- Failure paths ---
def test_model_failure_falls_back_to_template():
    req = load()[0]
    def broken(r, d): raise RuntimeError("service unavailable")
    text, source, problems = make_draft(req, 47, broken)
    assert source == "template-fallback" and "service unavailable" in problems[0]
    assert check_draft(text, req, 47) == []


def test_model_empty_output_falls_back():
    req = load()[0]
    _, source, problems = make_draft(req, 47, lambda r, d: "")
    assert source == "template-fallback" and "empty" in problems[0]


# --- Quality (NFR-B) ---
def test_draft_with_invented_fact_is_caught():
    req = load()[0]
    bad = template_draft(req, 47) + " Your office also missed a 99 day deadline."
    assert any("numbers not in the record" in p for p in check_draft(bad, req, 47))


def test_model_draft_with_invented_fact_falls_back():
    req = load()[0]
    liar = lambda r, d: template_draft(r, d) + " Penalty of 500 dollars applies."
    _, source, problems = make_draft(req, 47, liar)
    assert source == "template-fallback" and "rejected" in problems[0]


# --- End to end ---
def test_cli_end_to_end(tmp_path):
    log = tmp_path / "log.jsonl"
    answers = iter(["a", "r", "s", "q"])
    import io
    out = io.StringIO()
    cli_main(["--data", DATA, "--today", "2026-12-01", "--log", str(log)],
             input_fn=lambda prompt="": next(answers), out=out)
    events = AuditLog(str(log)).read()
    kinds = [e["event"] for e in events]
    assert kinds.count("flagged_overdue") == 8 and kinds.count("decision") == 3
    assert "8 request(s) need follow-up" in out.getvalue()
