"""Run N traces, then leave by MODE without flushing.

usage: python -m tests.load.sender.exits BATCH MODE N
  MODE: normal | sys_exit | exception | sigterm | sigint | os_exit | thread

``PAUSE`` seconds pass between the last run and the exit.
"""

from __future__ import annotations

import os
import signal
import sys
import threading
import time

from tests.load.sender import program

batch, mode, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
sdk = program.client(batch, f"exit-{mode}")
triage = program.build()


def work() -> None:
    for i in range(n):
        sdk.run_program(triage, ticket=f"exit-{mode} {i}: charged twice")


if mode == "thread":
    # A non-daemon thread still records after the main thread returns.
    def late() -> None:
        time.sleep(1.0)
        work()

    threading.Thread(target=late).start()
    sys.exit(0)

work()
time.sleep(float(os.environ.get("PAUSE", "0")))
if mode == "sys_exit":
    sys.exit(3)
if mode == "exception":
    raise RuntimeError("the program crashed after recording")
if mode == "sigterm":
    os.kill(os.getpid(), signal.SIGTERM)
if mode == "sigint":
    os.kill(os.getpid(), signal.SIGINT)
    time.sleep(1)
if mode == "os_exit":
    os._exit(0)
