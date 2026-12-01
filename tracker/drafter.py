"""Follow-up drafting. Template by default; an optional model function may be injected.

The drafter only ever sees one request record's fields. Output is a candidate:
it is checked against the record (NFR-B) and never sent automatically.
"""
import re

TEMPLATE = (
    "Subject: Follow-up on records request {request_id}\n\n"
    "Dear {contact_name},\n\n"
    "We are following up on our request {request_id} for {record_type}, "
    "sent on {date_sent} to {provider}. The expected turnaround was "
    "{days} days, and our records show this request is now {overdue} days past due. "
    "Please let us know the status or send the records at your earliest convenience.\n\n"
    "Thank you."
)


def template_draft(req, overdue_days):
    return TEMPLATE.format(request_id=req.request_id, contact_name=req.contact_name,
                           record_type=req.record_type, date_sent=req.date_sent.isoformat(),
                           provider=req.provider, days=req.expected_turnaround_days,
                           overdue=overdue_days)


def allowed_numbers(req, overdue_days):
    nums = set(re.findall(r"\d+", f"{req.request_id} {req.date_sent.isoformat()} "
                                  f"{req.expected_turnaround_days} {overdue_days}"))
    return nums


def check_draft(text, req, overdue_days):
    """Return a list of problems; empty means the draft is consistent with the record."""
    problems = []
    if not text or not text.strip():
        return ["empty draft"]
    if req.request_id not in text:
        problems.append("draft does not mention the request id")
    if req.provider not in text:
        problems.append("draft does not mention the provider")
    extra = set(re.findall(r"\d+", text)) - allowed_numbers(req, overdue_days)
    if extra:
        problems.append(f"draft contains numbers not in the record: {sorted(extra)}")
    return problems


def make_draft(req, overdue_days, model_fn=None):
    """Return (text, source, problems). Falls back to the template if the model fails or is inconsistent."""
    if model_fn is not None:
        try:
            text = model_fn(req, overdue_days)
            problems = check_draft(text, req, overdue_days)
            if not problems:
                return text, "model", []
            fallback_reason = "model draft rejected: " + "; ".join(problems)
        except Exception as e:  # service down, bad output, etc.
            fallback_reason = f"model error: {e}"
        text = template_draft(req, overdue_days)
        return text, "template-fallback", [fallback_reason]
    text = template_draft(req, overdue_days)
    return text, "template", check_draft(text, req, overdue_days)
