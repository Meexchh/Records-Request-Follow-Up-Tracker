"""Human review queue. Nothing is 'sent' without an explicit approve/edit decision."""
from dataclasses import dataclass, field

ACTIONS = {"approve", "edit", "reject", "escalate"}


@dataclass
class QueueItem:
    request: object
    draft: str
    source: str
    notes: list = field(default_factory=list)
    decision: str = None
    final_text: str = None


def decide(item, action, audit, edited_text=None):
    """Record a paralegal decision. Only approve/edit mark a message as ready to send."""
    if action not in ACTIONS:
        raise ValueError(f"unknown action '{action}'")
    if action == "edit":
        if not edited_text or not edited_text.strip():
            raise ValueError("edit requires non-empty text")
        item.final_text = edited_text
    elif action == "approve":
        item.final_text = item.draft
    else:
        item.final_text = None          # reject / escalate: nothing is sent
    item.decision = action
    audit.write("decision", item.request.request_id, action=action,
                ready_to_send=item.final_text is not None)
    return item
