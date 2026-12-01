"""Append-only audit log (JSON Lines)."""
import json
from datetime import datetime, timezone


class AuditLog:
    def __init__(self, path):
        self.path = path

    def write(self, event, request_id, **details):
        entry = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "event": event, "request_id": request_id, **details}
        with open(self.path, "a", encoding="utf-8") as f:   # append only
            f.write(json.dumps(entry) + "\n")
        return entry

    def read(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return [json.loads(line) for line in f if line.strip()]
        except FileNotFoundError:
            return []
