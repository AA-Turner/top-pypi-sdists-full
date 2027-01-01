# @scry.entry
# id: code.hypermock-real-check~9849913a
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:hypermock", "hypermock", "topic:spend-guard", "spend-guard", "topic:tests", "tests", "topic:opus", "opus"]
# summary: >
#   Makes real Opus hypermocks to time them against the 30 second target,
#   under the daily cap for real-call tests (spend-caps.yaml
#   anthropic-hypermock-test; one UTC day counts as one wake). The hypermock
#   command itself has no cap. Run: python -m agent.lib.hypermock_check
#   "<request>" ...; prints one JSON line per mock. Also: hypermock timing,
#   real Opus test, daily test cap, 30 second target check.
# rationale: >
#   The originator: "For the Haiku thing, no daily cap for the tool itself.
#   Yes, daily cap for executing tests."
# applies: timing hypermock against the real model, changing the test cap
# seeded_questions:
#   - "How do I time hypermock with real calls?"
#   - "What caps the real Opus tests of hypermock?"
# @scry.entry.end
"""Real-call hypermock check, capped per UTC day."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from agent.lib import hypermock as hm
from agent.lib import spend_guard
from agent.lib.root import resolve_project_root

PROVIDER = "anthropic-hypermock-test"
ESTIMATE_USD = 0.20  # one mock that fills the cap: 9,000 Opus output tokens and a short prompt


def identity() -> dict:
    return {"track": "hypermock-test", "instance": 0,
            "wake": "hypermock-test-" + time.strftime("%Y-%m-%d", time.gmtime())}


def checked_run(root: Path, request: str, **kwargs) -> dict:
    """One real mock, refused (SpendRefused) over the daily test cap."""
    grant = spend_guard.authorize(PROVIDER, ESTIMATE_USD, what="hypermock real-call check",
                                  identity=identity(), root=root)
    cost = ESTIMATE_USD
    try:
        job = hm.run(root, request, **kwargs)
        cost = job.get("cost_usd", 0.0 if job["status"] == "error" else ESTIMATE_USD)
        return job
    finally:
        spend_guard.settle(grant.call_id, round(cost, 6), root=root)


def main(argv: list[str]) -> int:
    root = resolve_project_root()
    for request in argv:
        try:
            job = checked_run(root, request, caller="control")
        except spend_guard.SpendRefused as exc:
            print(str(exc), file=sys.stderr)
            return 3
        print(json.dumps({k: job.get(k) for k in (
            "id", "request", "size", "theme", "status", "seconds", "over_target",
            "tokens_in", "tokens_out", "cost_usd", "error", "note")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
