"""Load and validate synthetic records-request data."""
import csv
from dataclasses import dataclass
from datetime import date

REQUIRED = ["request_id", "provider", "date_sent", "expected_turnaround_days", "status"]
VALID_STATUS = {"open", "received", "escalated"}


class ValidationError(ValueError):
    pass


@dataclass(frozen=True)
class RecordRequest:
    request_id: str
    matter_ref: str
    provider: str
    record_type: str
    date_sent: date
    expected_turnaround_days: int
    status: str
    contact_name: str

    @property
    def due_date(self):
        from datetime import timedelta
        return self.date_sent + timedelta(days=self.expected_turnaround_days)


def parse_row(row):
    """Convert one CSV row to a RecordRequest or raise ValidationError."""
    for field in REQUIRED:
        if not (row.get(field) or "").strip():
            raise ValidationError(f"{row.get('request_id') or '<no id>'}: missing required field '{field}'")
    try:
        sent = date.fromisoformat(row["date_sent"].strip())
    except ValueError:
        raise ValidationError(f"{row['request_id']}: invalid date_sent '{row['date_sent']}'")
    try:
        days = int(row["expected_turnaround_days"])
        if days <= 0:
            raise ValueError
    except ValueError:
        raise ValidationError(f"{row['request_id']}: invalid expected_turnaround_days")
    status = row["status"].strip().lower()
    if status not in VALID_STATUS:
        raise ValidationError(f"{row['request_id']}: invalid status '{row['status']}'")
    return RecordRequest(row["request_id"].strip(), (row.get("matter_ref") or "").strip(),
                         row["provider"].strip(), (row.get("record_type") or "records").strip(),
                         sent, days, status, (row.get("contact_name") or "Records Department").strip())


def load_requests(path):
    """Return (valid_requests, errors). Bad rows are reported, never silently dropped."""
    good, errors = [], []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                good.append(parse_row(row))
            except ValidationError as e:
                errors.append(str(e))
    return good, errors
