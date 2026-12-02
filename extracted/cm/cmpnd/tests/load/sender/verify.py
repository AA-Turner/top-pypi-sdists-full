"""Count what serve holds for one batch: traces, statuses, spans per trace and orphans.

usage: python -m tests.load.sender.verify BATCH EXPECTED_TRACES [--wait SECONDS]
"""

from __future__ import annotations

import collections
import sys
import time
from typing import Any

import cmpnd


def main() -> None:
    batch, expected = sys.argv[1], int(sys.argv[2])
    wait = float(sys.argv[sys.argv.index("--wait") + 1]) if "--wait" in sys.argv else 60.0
    sdk = cmpnd.Client()
    deadline = time.monotonic() + wait
    rows: list[dict[str, Any]] = []
    while True:
        rows = []
        offset = 0
        while True:
            page = sdk.list_traces(labels={"harness.batch": batch}, limit=200, offset=offset, all_history=True)
            rows += page
            if len(page) < 200:
                break
            offset += 200
        if len(rows) >= expected or time.monotonic() > deadline:
            break
        time.sleep(3)
    statuses = collections.Counter(row.get("status") for row in rows)
    scenarios = collections.Counter((row.get("labels") or {}).get("harness.scenario") for row in rows)
    spans: collections.Counter[int] = collections.Counter()
    orphans = 0
    for row in rows[:400]:
        got = sdk.get_trace(row["trace_id"])["spans"]
        spans[len(got)] += 1
        ids = {span.get("span_id") for span in got}
        orphans += sum(1 for span in got if span.get("parent_span_id") and span.get("parent_span_id") not in ids)
    print(
        f"batch {batch}: {len(rows)}/{expected} traces; status {dict(statuses)}; "
        f"spans/trace {dict(sorted(spans.items()))}; orphan spans {orphans}; scenario {dict(scenarios)}"
    )


if __name__ == "__main__":
    main()
