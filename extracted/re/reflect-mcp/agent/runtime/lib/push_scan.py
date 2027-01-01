# @scry.entry
# id: code.dispatch-push-scan~b874f089
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:runtime", "runtime", "topic:dispatch", "dispatch", "topic:push-notifications", "push-notifications"]
# summary: >
#   The dispatcher's push scan thread. PushScan runs
#   push_notifier.notify_new_pushes beside the tick and writes one
#   dispatch.push-scan line (seconds, files, fresh, sent) when it ends.
#   The tick joins it with a 30 s timeout after the wakes are started and
#   writes "dispatch.push-scan timeout" when it has not ended. Also: push
#   notifier thread, push-join phase, late push notification, daemon
#   thread cut off at exit.
# rationale: >
#   The dispatcher exits by itself, so a thread it does not wait for is cut
#   off: on 2026-12-26 the scan was cut off on 52 of 60 ticks.
# applies: >
#   reading a dispatch.push-scan line, changing how the tick waits for the
#   push notifier, debugging late pushes
# seeded_questions:
#   - "What does the dispatch.push-scan log line mean?"
#   - "Does the dispatcher wait for the push notifier?"
#   - "dispatch.push-scan timeout"
# @scry.entry.end
"""The dispatcher's push-notification scan, run in a thread the tick joins."""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

JOIN_TIMEOUT_S = 30.0


def _log(text: str) -> None:
    # One write, so the line is not split by a line of the main thread.
    sys.stdout.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {text}\n")
    sys.stdout.flush()


class PushScan:
    """One push scan in a thread, for a process that exits by itself."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._lock = threading.Lock()
        self._reported = False  # the tick's one line has been written
        self._thread = threading.Thread(target=self._run, daemon=True, name="push-notifier")

    def start(self) -> None:
        self._thread.start()

    def _run(self) -> None:
        started = time.monotonic()
        stats = {"files": 0, "fresh": 0, "sent": 0}
        try:
            from agent.lib import push_notifier  # noqa: PLC0415
            push_notifier.notify_new_pushes(self._root, stats=stats)
        except Exception as exc:  # noqa: BLE001
            print(f"[dispatch] push notifier error: {exc}", file=sys.stderr, flush=True)
        finally:
            with self._lock:
                if not self._reported:
                    self._reported = True
                    _log(f"dispatch.push-scan seconds={time.monotonic() - started:.2f} "
                         f"files={stats['files']} fresh={stats['fresh']} sent={stats['sent']}")

    def join(self, timeout: float = JOIN_TIMEOUT_S) -> None:
        self._thread.join(timeout=timeout)
        with self._lock:
            if not self._reported:
                self._reported = True
                _log("dispatch.push-scan timeout")
