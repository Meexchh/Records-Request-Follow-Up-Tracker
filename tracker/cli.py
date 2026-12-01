"""Command-line review interface (stdlib only).

Usage: python -m tracker.cli [--data data/requests.csv] [--today YYYY-MM-DD] [--log audit_log.jsonl]
"""
import argparse
import sys
from datetime import date

from .audit import AuditLog
from .pipeline import build_queue
from .review import decide
from .store import load_requests


def main(argv=None, input_fn=input, out=sys.stdout):
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data/requests.csv")
    p.add_argument("--today", default=date.today().isoformat())
    p.add_argument("--log", default="audit_log.jsonl")
    a = p.parse_args(argv)
    today = date.fromisoformat(a.today)
    audit = AuditLog(a.log)

    requests, errors = load_requests(a.data)
    for e in errors:
        print(f"DATA ERROR: {e}", file=out)
        audit.write("data_error", e.split(":")[0], message=e)
    queue = build_queue(requests, today, audit)
    print(f"{len(queue)} request(s) need follow-up as of {today}.", file=out)

    for item in queue:
        r = item.request
        print(f"\n--- {r.request_id} | {r.provider} | due {r.due_date} ---", file=out)
        print(f"[draft source: {item.source}]", file=out)
        print(item.draft, file=out)
        while True:
            ans = input_fn("(a)pprove / (e)dit / (r)eject / e(s)calate / (q)uit > ").strip().lower()
            if ans == "q":
                print("Stopped. Undecided items stay unsent.", file=out)
                return 0
            mapping = {"a": "approve", "e": "edit", "r": "reject", "s": "escalate"}
            if ans not in mapping:
                print("Please choose a, e, r, s, or q.", file=out)
                continue
            try:
                text = input_fn("New text > ") if ans == "e" else None
                decide(item, mapping[ans], audit, text)
            except ValueError as err:
                print(f"Error: {err}", file=out)
                continue
            print(f"Recorded: {item.decision}", file=out)
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
