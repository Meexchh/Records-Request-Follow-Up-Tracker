"""Detect -> draft -> queue. The pipeline never decides or sends."""
from .detector import find_overdue, days_overdue
from .drafter import make_draft
from .review import QueueItem


def build_queue(requests, today, audit, grace_days=0, model_fn=None):
    queue = []
    for req in find_overdue(requests, today, grace_days):
        over = days_overdue(req, today)
        audit.write("flagged_overdue", req.request_id, days_overdue=over)
        text, source, problems = make_draft(req, over, model_fn)
        audit.write("draft_created", req.request_id, source=source, problems=problems)
        queue.append(QueueItem(req, text, source, notes=problems))
    return queue
