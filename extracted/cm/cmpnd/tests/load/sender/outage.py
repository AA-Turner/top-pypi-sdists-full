"""RATE runs a second for SECONDS, with serve unreachable from DOWN_AT to UP_AT.

usage: python -m tests.load.sender.outage BATCH DOWN_FILE RATE SECONDS DOWN_AT UP_AT

Run it through ``outage_proxy`` (``HTTPS_PROXY``), which cuts its tunnels while
DOWN_FILE exists. Reports health and peak RSS every 5 s, then flushes and reports
what was dropped.
"""

from __future__ import annotations

import os
import pathlib
import resource
import sys
import time

import cmpnd
from tests.load.sender import program

batch, down_file = sys.argv[1], pathlib.Path(sys.argv[2])
rate, seconds, down_at, up_at = (float(x) for x in sys.argv[3:7])
sdk = program.client(batch, f"outage-{os.environ.get('OUTAGE_MODE', 'refuse')}")
triage = program.build()
began = time.monotonic()
runs = 0
reported = 0.0
while (now := time.monotonic() - began) < seconds:
    if down_at <= now < up_at:
        down_file.touch()
    elif down_file.exists():
        down_file.unlink()
    sdk.run_program(triage, ticket=f"outage {runs}: charged twice")
    runs += 1
    if now - reported >= 5:
        reported = now
        health = cmpnd.sender_health()
        # ru_maxrss is in bytes on macOS and in KiB on Linux.
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == "darwin" else 2**10)
        print(
            f"t={now:5.1f}s ran={runs} exported={health.exported} queued={health.queued} "
            f"held={health.held_bytes / 2**20:.1f}MiB dropped={health.dropped} errored={health.errored} "
            f"maxrss={rss:.0f}MiB",
            flush=True,
        )
    time.sleep(max(0.0, runs / rate - (time.monotonic() - began)))
if down_file.exists():
    down_file.unlink()
flush_began = time.monotonic()
flushed = cmpnd.flush(120.0)
health = cmpnd.sender_health()
print(
    f"ran={runs}; flush -> {flushed} in {time.monotonic() - flush_began:.1f}s; exported={health.exported} "
    f"dropped={health.dropped} {health.dropped_by_reason} errored={health.errored}",
    flush=True,
)
