"""Diagnostic test: verify ContextVar propagation to worker threads.

ContextVar.set() does NOT propagate across plain threading.Thread unless the thread
is started via contextvars.copy_context().run(...). This test proves whether the
current config is readable from a background thread, as it is when a program traced
on a worker thread drafts its trace.
"""

from __future__ import annotations

import threading

import pytest

import cmpnd
from cmpnd.trace_lifecycle import TraceDraft


@pytest.fixture(autouse=True)
def reset_config():
    """Reset module-global config after each test."""
    yield
    import cmpnd.configuration

    cmpnd.configuration._config = None


def test_project_readable_from_worker_thread():
    """Config project set on main thread must be visible in a worker thread.

    With ContextVar this failed silently (worker saw None). With a module-global
    the value is shared across all threads as expected for a singleton config.
    """
    cmpnd.configure(api_key="ct_test", project="rag-v1")
    result: dict = {}

    def worker():
        result["labels"] = TraceDraft(module_class="p").start().labels

    t = threading.Thread(target=worker)
    t.start()
    t.join()

    assert result["labels"]["project"] == ("rag-v1",), (
        f"Config not visible in worker thread: got {result['labels'].get('project')!r}"
    )
