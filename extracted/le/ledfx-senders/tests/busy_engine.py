"""Call a sender while another thread holds its engine's lock."""

import sys
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from ledfx_senders import _native

# A slow runner can stop a thread for several seconds between two lines. No wait
# may be shorter than the gate's own limit (native/src/test_gate.rs).
SECONDS = 30


def assert_waits_without_the_gil(
    hold_lock: Callable[[_native._TestLockGate], None], call: Callable[[], object]
) -> None:
    """Run `call` while the lock is held, and fail if it keeps the GIL meanwhile.

    It then stops this thread as well, so nothing opens the gate until the gate
    gives up.
    """
    gate = _native._TestLockGate()
    attempted, completed = threading.Event(), threading.Event()

    def contend() -> None:
        attempted.set()
        call()
        completed.set()

    # Without a periodic switch between attempted.set() and the native call, this
    # thread only runs again once that call has let the GIL go.
    interval = sys.getswitchinterval()
    try:
        sys.setswitchinterval(2 * SECONDS)
        with ThreadPoolExecutor(max_workers=2) as pool:
            holder = pool.submit(hold_lock, gate)
            gate.wait_entered()
            waiter = pool.submit(contend)
            try:
                assert attempted.wait(SECONDS), "the call never began"
                assert not gate.timed_out, "the call kept the GIL"
                assert not completed.is_set(), "the call did not wait for the lock"
            finally:
                gate.release()
            holder.result(timeout=SECONDS)
            waiter.result(timeout=SECONDS)
        assert completed.is_set() and not gate.timed_out
    finally:
        sys.setswitchinterval(interval)
        gate.release()
