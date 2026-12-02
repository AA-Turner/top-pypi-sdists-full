"""N sequential runs in one process, which exits without an explicit flush.

usage: python -m tests.load.sender.baseline BATCH N
"""

from __future__ import annotations

import sys
import time

import cmpnd
from tests.load.sender import program

batch, n = sys.argv[1], int(sys.argv[2])
sdk = program.client(batch, "baseline")
triage = program.build()
started = time.monotonic()
for i in range(n):
    sdk.run_program(triage, ticket=f"ticket {i}: I was charged twice")
print(f"ran {n} in {time.monotonic() - started:.2f}s; health={cmpnd.sender_health()}", flush=True)
