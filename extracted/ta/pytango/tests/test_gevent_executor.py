# SPDX-FileCopyrightText: All Contributors to the PyTango project
# SPDX-License-Identifier: LGPL-3.0-or-later
import threading
import time

import gevent

from tango.gevent_executor import GeventExecutor


def test_submit_from_concurrent_foreign_threads_does_not_hang():
    # A lost hand-off to the hub is a race, so submissions are repeated for a
    # while to make it show up; a few threads hit it faster than many.
    n_threads = 3
    duration = 10.0
    join_timeout = 5.0

    executor = GeventExecutor()
    stop = threading.Event()
    counts = [0] * n_threads

    def submit_loop(index):
        while not stop.is_set():
            executor.submit(lambda: None)
            counts[index] += 1

    threads = [threading.Thread(target=submit_loop, args=(i,), daemon=True) for i in range(n_threads)]
    for thread in threads:
        thread.start()

    # The hub runs in this thread, so it must keep yielding instead of blocking
    deadline = time.monotonic() + duration
    while time.monotonic() < deadline:
        gevent.sleep(0.05)
    stop.set()
    deadline = time.monotonic() + join_timeout
    while any(t.is_alive() for t in threads) and time.monotonic() < deadline:
        gevent.sleep(0.05)

    stuck = [i for i, t in enumerate(threads) if t.is_alive()]
    assert not stuck, f"threads {stuck} stuck in submit, submissions: {counts}"
    assert all(counts)
