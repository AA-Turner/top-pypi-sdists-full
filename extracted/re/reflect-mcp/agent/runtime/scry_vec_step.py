# @scry.entry
# id: code.scry-vec-sync-step~ac1480d4
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:runtime", "runtime", "topic:scry-vec", "scry-vec", "dispatch", "scheduling"]
# summary: >
#   Dispatcher step that starts one detached `scry_vec.sync` every 10 minutes once the
#   first vector build has finished; output to /tmp/reflect-scry-vec-sync.log; never stops
#   a tick. Also: scry-vec schedule, sync every 10 minutes, start_if_due, dispatcher vector sync.
# rationale: >
#   Keeps the vector index current with scry's marker text without anyone running sync by hand.
# applies: >
#   changing how often the vector index syncs, debugging a stale scry-vec.db, adding another detached dispatcher step
# seeded_questions:
#   - "How often does the scry vector index sync?"
#   - "scry-vec sync log location"
# @scry.entry.end
"""Scry-vec sync step: every SYNC_INTERVAL_S the dispatcher starts one
detached `sync` of the vector sidecar (agent/lib/scry_vec.py), so the index
follows scry's marker text. No round starts until the first build has
finished (that build is run by hand: `reflect scry-vec sync`). A sync that
finds another one running exits at once, and a failure here never stops a
dispatcher tick. Output goes to /tmp/reflect-scry-vec-sync.log."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

LOG = "/tmp/reflect-scry-vec-sync.log"


def start_if_due(root: Path, now: float | None = None) -> bool:
    try:
        from agent.lib import scry_vec as sv  # noqa: PLC0415
        if not sv.sync_due(root, now):
            return False
        with open(LOG, "a") as log_fd:
            subprocess.Popen(
                ["nice", "-n", "10", sys.executable, "-m",
                 "agent.runtime.scry_vec_step", "--root", str(root)],
                cwd=str(root), start_new_session=True,
                stdin=subprocess.DEVNULL, stdout=log_fd, stderr=log_fd)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[scry-vec] start error: {exc}", file=sys.stderr)
        return False


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m agent.runtime.scry_vec_step")
    ap.add_argument("--root", default=None)
    args = ap.parse_args(argv)
    from agent.lib import scry_vec as sv  # noqa: PLC0415
    res = sv.sync(sv.FastEmbedder(), max_seconds=600)
    print(f"scry-vec sync: {res}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
