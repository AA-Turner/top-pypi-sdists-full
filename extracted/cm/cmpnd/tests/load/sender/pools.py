"""multiprocessing: configure in the parent, run the program in pool workers.

usage: python -m tests.load.sender.pools BATCH METHOD EXIT N
  METHOD: fork | spawn | forkserver
  EXIT:   join      pool.close(); pool.join(), documented to deliver
          with      leave ``with Pool()``, which terminates the workers and loses their records
          flushtask cmpnd.flush() at the end of every task, inside ``with Pool()``
"""

from __future__ import annotations

import multiprocessing as mp
import os
import sys
import time
from typing import Any

import cmpnd
from tests.load.sender import program

batch, method, exit_mode, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
scenario = f"mp-{method}-{exit_mode}"
_sdk: cmpnd.Client | None = None
_triage: Any = None


def task(i: int) -> int:
    global _sdk, _triage
    if _sdk is None:
        # spawn and forkserver children import this module fresh, so they build their own client.
        _sdk = program.client(batch, scenario)
        _triage = program.build()
    _sdk.run_program(_triage, ticket=f"{scenario} {i}: I was charged twice")
    if exit_mode == "flushtask":
        cmpnd.flush(5.0)
    return os.getpid()


if __name__ == "__main__":
    # Configure in the parent before forking, as the README says. With fork the
    # children inherit this client.
    _sdk = program.client(batch, scenario)
    _triage = program.build()
    _sdk.run_program(_triage, ticket=f"{scenario} parent: before the pool")
    context = mp.get_context(method)
    began = time.monotonic()
    if exit_mode == "join":
        pool = context.Pool(6)
        pids = pool.map(task, range(n))
        pool.close()
        pool.join()
    else:
        with context.Pool(6) as pool:
            pids = pool.map(task, range(n))
    print(f"{scenario}: {n} tasks on {len(set(pids))} workers in {time.monotonic() - began:.1f}s", flush=True)
