# <!-- @scry.entry
# id: code.thread-remaining-report~a8754367
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:turns-remaining", "turns-remaining", "topic:benchmarks", "benchmarks", "topic:measurement", "measurement"]
# summary: >
#   Measures how often the Threads ring's range of total turns (similar
#   finished threads, p25 to p75) held the turns a finished thread really
#   took, at several points in the thread. Run
#   python3 -m agent.runtime.benchmark.remaining_report --since DATE.
#   Also: range coverage, one-week report, progress ring.
# applies: >
#   reporting whether the progress ring should stay on, measuring the
#   ring's range
# seeded_questions:
#   - "How often does the ring's range hold the actual turns?"
#   - "remaining report threads turns coverage"
# @scry.entry.end -->
"""How often the Threads ring's range held the turns threads really took.

    python3 -m agent.runtime.benchmark.remaining_report [--since 2026-12-27]

For every thread finished since the date, the range is worked out as the
ring would have drawn it after 0, 25 and 75 turns, from threads finished
before this one was declared, and compared with the turns it took.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.remaining import corpus, figure

CHECKPOINTS = (0, 25, 75)


def load(db_path: Path) -> list[dict]:
    """extras of every finished (accepted) thread."""
    return [
        r["extras"] for r in Records.for_db(db_path).deliverables(
            where=lambda ex: ex.get("lifecycle_status") == "accepted")
    ]


def measure(threads: list[dict], since: str = "") -> dict:
    finished = corpus(threads)
    points = [{"turns_used": n, "alive": 0, "with_range": 0, "inside": 0} for n in CHECKPOINTS]
    counted = 0
    for ex in threads:
        actual = ex.get("actual_turns")
        if (ex.get("actuals_partial") or not isinstance(actual, (int, float)) or actual <= 0
                or str(ex.get("closed_at") or "") < since):
            continue
        counted += 1
        declared = str(ex.get("estimate_declared_at") or ex.get("closed_at") or "")
        before = [p for p in finished if p.closed_at < declared]
        start = {**ex, "wakes": []}
        for point in points:
            if actual <= point["turns_used"]:
                continue
            point["alive"] += 1
            got = figure(start, before, float(point["turns_used"]))
            if got and got["low"] is not None:
                point["with_range"] += 1
                point["inside"] += got["low"] <= actual <= got["high"]
    return {"finished_threads": counted, "checkpoints": points}


def render(result: dict) -> str:
    lines = [f"Finished threads with turns: {result['finished_threads']}.", "",
             "| turns used | threads with a range | actual inside it | without a range |",
             "|---|---|---|---|"]
    for p in result["checkpoints"]:
        share = f"{round(100 * p['inside'] / p['with_range'])}%" if p["with_range"] else "-"
        lines.append(f"| {p['turns_used']} | {p['with_range']} | {share} | {p['alive'] - p['with_range']} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    from agent.lib.root import resolve_project_root
    from agent.lib.scry_path import resolve_project_db

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--since", default="", help="only threads closed on or after this ISO date")
    args = parser.parse_args(argv)
    print(render(measure(load(resolve_project_db(Path(resolve_project_root()))), args.since)))


if __name__ == "__main__":
    main()
