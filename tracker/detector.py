"""Rule-based overdue / stalled detection. Thresholds are explicit parameters."""
from datetime import date


def days_overdue(req, today):
    return (today - req.due_date).days


def find_overdue(requests, today, grace_days=0):
    """Open requests past due_date + grace_days. Received/escalated requests are never flagged."""
    flagged = [r for r in requests if r.status == "open" and days_overdue(r, today) > grace_days]
    return sorted(flagged, key=lambda r: days_overdue(r, today), reverse=True)
