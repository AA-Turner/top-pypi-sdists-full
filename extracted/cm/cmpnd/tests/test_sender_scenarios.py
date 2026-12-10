"""The setups customers run the SDK in, each in a fresh interpreter.

Each scenario sends to a loopback server and checks what arrived. Running them in a
fresh interpreter keeps the suite's own threads out of every fork, and gives each
process a sender of its own, as a customer's process has.
``docs/plans/2026-11-12-sdk-single-sender.md``, "Test matrix", lists them.
"""

from __future__ import annotations

import importlib.util
import os
import sys
import time

import pytest

from tests import _fresh_interpreter

needs_fork = pytest.mark.skipif(not hasattr(os, "fork"), reason="needs os.fork")


def _run(script: str, **kwargs) -> str:
    result = _fresh_interpreter.run(script, **kwargs)
    assert result.returncode == 0, result.stderr[-4000:]
    return result.stdout


@needs_fork
def test_a_forked_child_that_records_sends_its_own_records_once() -> None:
    """The child uses the lane its parent started and never calls start, as a
    multiprocessing child does. Its record arrives, and the parent's are not sent
    again by the child."""
    out = _run(
        """
        from cmpnd_ingest.exporter_http import BatchExporter

        server = IngestServer()
        exporter = BatchExporter(Config(endpoint=server.url))
        exporter.start()
        exporter.export_span(Span("t-parent"))
        assert exporter.flush(5.0)

        pid = os.fork()
        if pid == 0:
            exporter.export_span(Span("t-child"))
            os._exit(0 if exporter.flush(5.0) else 1)
        _, status = os.waitpid(pid, 0)
        assert os.waitstatus_to_exitcode(status) == 0, "the child's flush did not complete"
        assert server.wait_for(2)
        print(sorted(p for p in server.paths if p.endswith("/spans")))
        """
    )
    assert out.strip() == "['/api/v1/traces/t-child/spans', '/api/v1/traces/t-parent/spans']"


@needs_fork
def test_the_parent_keeps_sending_after_a_fork() -> None:
    _run(
        """
        from cmpnd_ingest.exporter_http import BatchExporter

        server = IngestServer()
        exporter = BatchExporter(Config(endpoint=server.url))
        exporter.start()
        exporter.export_span(Span("t-before"))
        assert exporter.flush(5.0)
        pid = os.fork()
        if pid == 0:
            os._exit(0)
        os.waitpid(pid, 0)
        exporter.export_span(Span("t-after"))
        assert exporter.flush(5.0)
        assert server.wait_for(2)
        """
    )


@pytest.mark.parametrize("method", ["fork", "spawn", "forkserver"])
def test_multiprocessing_children_send_their_records(method: str) -> None:
    import multiprocessing

    if method not in multiprocessing.get_all_start_methods():
        pytest.skip(f"{method} is not available here")
    _run(
        f"""
        import multiprocessing
        from cmpnd_ingest.exporter_http import BatchExporter

        def work(url, n):
            exporter = BatchExporter(Config(endpoint=url))
            exporter.start()
            exporter.export_span(Span(f"t-child-{{n}}"))
            return exporter.flush(5.0)

        if __name__ == "__main__":
            server = IngestServer()
            # The parent records first, so a fork child inherits a running sender.
            parent = BatchExporter(Config(endpoint=server.url))
            parent.start()
            parent.export_span(Span("t-parent"))
            assert parent.flush(5.0)
            context = multiprocessing.get_context({method!r})
            with context.Pool(2) as pool:
                assert all(pool.starmap(work, [(server.url, n) for n in range(4)]))
            assert server.wait_for(5)
        """
    )


@pytest.mark.parametrize("method", ["fork", "spawn", "forkserver"])
def test_a_multiprocessing_child_that_never_flushes_sends_at_exit(method: str) -> None:
    """Before Python 3.13 a multiprocessing child leaves through ``os._exit`` after
    ``threading._shutdown``, so ``atexit`` handlers never run there. The exit flush
    must run from the threading shutdown hook too."""
    import multiprocessing

    if method not in multiprocessing.get_all_start_methods():
        pytest.skip(f"{method} is not available here")
    _run(
        f"""
        import multiprocessing
        from cmpnd_ingest.exporter_http import BatchExporter

        exporters = []

        def work(url, n):
            # Kept, as the SDK keeps its exporter: the sender holds a lane only weakly.
            exporters.append(BatchExporter(Config(endpoint=url, flush_interval_seconds=60)))
            exporters[-1].start()
            exporters[-1].export_span(Span(f"t-child-{{n}}"))

        if __name__ == "__main__":
            server = IngestServer()
            parent = BatchExporter(Config(endpoint=server.url))
            parent.start()
            parent.export_span(Span("t-parent"))
            assert parent.flush(5.0)
            context = multiprocessing.get_context({method!r})
            children = [context.Process(target=work, args=(server.url, n)) for n in range(3)]
            for child in children:
                child.start()
            for child in children:
                child.join(30)
            assert [child.exitcode for child in children] == [0, 0, 0]
            assert server.wait_for(4, timeout=5), server.paths
        """
    )


def test_flush_sends_everything_before_a_serverless_handler_returns() -> None:
    """A serverless platform may freeze the process the moment the handler returns."""
    _run(
        """
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        server = IngestServer()
        configs = [Config(endpoint=server.url, api_key=f"k{n}", flush_interval_seconds=60) for n in range(3)]
        lanes = [BatchExporter(config) for config in configs]
        for lane in lanes:
            lane.start()
            lane.export_span(Span("t-handler"))
        assert sender.flush(2.0)
        assert server.wait_for(3, timeout=0.1)
        """
    )


def test_one_sender_thread_serves_every_key() -> None:
    _run(
        """
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        def ours():
            # The ingest server answers each request on a thread of its own, which
            # may still be finishing after the answer arrived.
            return [t for t in threading.enumerate() if "process_request_thread" not in t.name]

        server = IngestServer()
        before = ours()
        lanes = [BatchExporter(Config(endpoint=server.url, api_key=f"k{n}")) for n in range(5)]
        for lane in lanes:
            lane.start()
            lane.export_span(Span("t"))
        assert sender.flush(5.0)
        # The sender's thread is a raw OS thread, so threading does not list it.
        assert ours() == before, threading.enumerate()
        health = sender.health()
        assert health.running and health.lanes == 5 and health.exported == 5, health
        """
    )


def test_the_sender_thread_imports_nothing() -> None:
    """Neither the sender thread nor its encoding threads import. A thread that is
    importing holds the module's import lock, and a fork at that
    moment leaves the lock held for ever in the child. A preloading server forks its
    workers just after its first trace starts the sender, so a sender that imported
    on its own thread could hang a worker's first send. The caller imports it all."""
    out = _run(
        """
        imports = []

        def audit(event, args):
            if event == "import":
                imports.append((threading.get_ident(), args[0]))

        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        server = IngestServer()
        exporter = BatchExporter(Config(endpoint=server.url))
        exporter.start()
        sys.addaudithook(audit)
        exporter.export_span(Span("t-1"))
        assert exporter.flush(5.0)
        exporter.export_span(Span("t-2"))
        assert exporter.flush(5.0)
        ours = {sender.existing()._thread_ident, *sender.existing().encoder.idents}
        assert len(ours) > 1, "no encoding thread ran"
        print(sorted({name for ident, name in imports if ident in ours}))
        """
    )
    assert out.strip() == "[]"


def test_the_sender_thread_builds_no_tls_context() -> None:
    """Loading CA certificates holds OpenSSL's locks. A preloading server that forks
    while the sender thread loads them leaves those locks held for ever in the
    worker, whose sender then hangs building its own context. The caller builds the
    context before any fork, and every process reuses it."""
    out = _run(
        """
        import _thread
        import ssl

        loaded = []
        real = ssl.SSLContext.load_verify_locations

        def recording(self, *args, **kwargs):
            loaded.append(_thread.get_ident())
            return real(self, *args, **kwargs)

        ssl.SSLContext.load_verify_locations = recording
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        server = IngestServer()
        exporter = BatchExporter(Config(endpoint=server.url))
        exporter.start()
        exporter.export_span(Span("t-1"))
        assert exporter.flush(5.0)
        pid = os.fork()
        if pid == 0:
            exporter.export_span(Span("t-child"))
            os._exit(0 if exporter.flush(5.0) else 1)
        assert os.waitpid(pid, 0)[1] == 0
        ours = {sender.existing()._thread_ident, *sender.existing().encoder.idents}
        print(len(loaded), sum(1 for ident in loaded if ident in ours))
        """
    )
    assert out.strip() == "1 0"


def test_a_forked_child_calls_the_api_without_reading_the_system_proxy_settings() -> None:
    """On macOS httpx reads the proxy settings through CoreFoundation, which can crash
    the forked child of a multi-threaded parent. The SDK's API client routes by the
    settings its parent resolved, as the sender's clients do."""
    _run(
        """
        import urllib.request
        import cmpnd
        from cmpnd import _http

        server = IngestServer()
        cmpnd.configure(api_key="ck_test", endpoint=server.url)
        pid = os.fork()
        if pid == 0:
            def refuse():
                os._exit(3)

            # Every module that bound the function, httpx's among them.
            original = urllib.request.getproxies
            for module in list(sys.modules.values()):
                if getattr(module, "getproxies", None) is original:
                    module.getproxies = refuse
            with _http.new_client(timeout=5.0) as client:
                answer = client.post(server.url + "/api/v1/traces/t-api/spans", json={})
            os._exit(0 if answer.status_code == 200 else 4)
        status = os.waitpid(pid, 0)[1]
        assert status == 0, os.waitstatus_to_exitcode(status)
        assert server.paths == ["/api/v1/traces/t-api/spans"], server.paths
        """
    )


def test_records_queued_at_exit_are_sent() -> None:
    """The exit flush sends what is queued, within its deadline. The child queues one
    record with a minute's flush interval and returns, so only the exit flush sends it.
    The endpoint is a host name, which the exit flush must resolve after the
    interpreter has shut down asyncio's default thread pool."""
    child = _fresh_interpreter.PRELUDE + (
        "from cmpnd_ingest.exporter_http import BatchExporter\n"
        "exporter = BatchExporter(Config(endpoint=sys.argv[1], flush_interval_seconds=60))\n"
        "exporter.start()\n"
        'exporter.export_span(Span("t-exit"))\n'
    )
    out = _run(
        """
        import subprocess
        server = IngestServer()
        endpoint = server.url.replace("127.0.0.1", "localhost")
        subprocess.run([sys.executable, "-I", "-c", sys.argv[1], endpoint], check=True)
        print(server.wait_for(1, timeout=2.0))
        """,
        args=(child,),
    )
    assert out.strip() == "True"


def test_a_sender_that_cannot_start_never_fails_the_caller_when_warnings_are_errors() -> None:
    _run(
        """
        import warnings
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        def refuse(target):
            raise RuntimeError("can't start new thread")

        sender._start_os_thread = refuse
        warnings.simplefilter("error")
        exporter = BatchExporter(Config(endpoint=IngestServer().url))
        exporter.start()
        exporter.export_span(Span("t"))
        assert sender.health().start_failures == 1
        """
    )


def test_a_sender_whose_loop_cannot_be_built_never_holds_up_the_caller() -> None:
    """The thread starts but fails before its loop runs. The caller returns at once,
    the next caller warns with the thread's own error from the user's line, and the
    retry waits out the backoff from the moment the thread failed."""
    _run(
        """
        import warnings
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        def refuse():
            raise OSError("no selector for you")

        real_loop = sender._new_event_loop
        sender._new_event_loop = refuse
        sender._FIRST_RETRY_SECONDS = 0.5
        server = IngestServer()
        exporter = BatchExporter(Config(endpoint=server.url))
        exporter.start()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            began = time.monotonic()
            exporter.export_span(Span("t-1"))
            assert time.monotonic() - began < 0.5, "the caller waited for the sender to start"
            deadline = time.monotonic() + 5.0
            while sender.health().start_failures == 0 and time.monotonic() < deadline:
                time.sleep(0.01)
            began = time.monotonic()
            exporter.export_span(Span("t-2"))
            assert time.monotonic() - began < 0.5, "the caller waited on a failed sender"
        unavailable = [w for w in caught if issubclass(w.category, sender.SenderUnavailableWarning)]
        assert len(unavailable) == 1, [str(w.message) for w in caught]
        assert "OSError: no selector for you" in str(unavailable[0].message), unavailable[0].message
        assert unavailable[0].filename == __file__, unavailable[0].filename
        assert sender.health().start_failures == 1, "a record within the backoff started the thread again"

        sender._new_event_loop = real_loop
        time.sleep(0.6)
        exporter.export_span(Span("t-3"))
        assert exporter.flush(5.0)
        assert server.wait_for(1)
        assert sender.health().running and sender.health().start_failures == 0
        """
    )


def test_a_trace_that_finishes_while_the_sender_thread_starts_leaves_at_once() -> None:
    """A finished trace wakes its lane, and the sender thread starts on a process's
    first record. A trace that finished before the thread's loop ran found no loop to
    wake, so it waited out the flush interval. Its lane's task now runs a turn at once
    when a wake came before the task existed, as it does for a flush."""
    out = _run(
        """
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        real_loop = sender._new_event_loop
        finished = threading.Event()

        def held_loop():
            # The sender thread builds its loop only once the trace has finished.
            finished.wait(10.0)
            return real_loop()

        sender._new_event_loop = held_loop
        server = IngestServer()
        exporter = BatchExporter(Config(endpoint=server.url, flush_interval_seconds=60.0))
        exporter.start()
        exporter.export_trace_start(Start("t-first"))
        exporter.export_trace_finalize(Trace("t-first", streaming=True))
        assert not sender.current().running, "the loop ran before the trace finished"
        finished.set()
        # Well short of the 60 s interval, and long enough for a loaded machine.
        assert server.wait_for(2, timeout=10.0), "the finished trace waited for the flush interval"
        print(sorted(server.paths))
        """
    )
    assert out.strip() == "['/api/v1/traces/t-first/finalize', '/api/v1/traces/t-first/start']"


def test_a_sender_that_cannot_start_warns_once_counts_its_drops_and_retries() -> None:
    _run(
        """
        import warnings
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        def refuse(target):
            raise RuntimeError("can't start new thread")

        real_start = sender._start_os_thread
        sender._start_os_thread = refuse
        sender._FIRST_RETRY_SECONDS = 0.05
        server = IngestServer()
        exporter = BatchExporter(Config(endpoint=server.url, max_queue_size=2))
        exporter.start()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            for _ in range(5):
                exporter.export_span(Span("t"))
        unavailable = [w for w in caught if issubclass(w.category, sender.SenderUnavailableWarning)]
        assert len(unavailable) == 1, [str(w.message) for w in caught]
        assert "can't start new thread" in str(unavailable[0].message)
        assert exporter.health().dropped_by_reason == {"sender_unavailable": 3}, exporter.health()
        assert sender.health().start_failures >= 1 and not sender.health().running

        sender._start_os_thread = real_start
        time.sleep(0.2)
        exporter.export_span(Span("t-later"))
        assert exporter.flush(5.0) is False, "the three records it shed were never sent"
        assert server.wait_for(1)
        assert exporter.flush(5.0) is True
        """
    )


@pytest.mark.skipif(importlib.util.find_spec("gevent") is None, reason="needs the fork-matrix group")
def test_under_gevent_the_sender_is_a_real_thread() -> None:
    _run(
        """
        from gevent import monkey
        monkey.patch_all()
        import gevent
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        server = IngestServer()
        # A host name, so the sender resolves it, which asyncio would do on a thread
        # pool that gevent turns into greenlets.
        exporter = BatchExporter(Config(endpoint=server.url.replace("127.0.0.1", "localhost")))
        exporter.start()

        def handler():
            exporter.export_span(Span("t-greenlet"))
            return exporter.flush(5.0)

        assert gevent.spawn(handler).get(timeout=10)
        assert server.wait_for(1)
        assert sender.existing()._thread_ident != threading.get_ident()
        """
    )


@pytest.mark.skipif(sys.platform == "win32", reason="the scenario is POSIX")
@pytest.mark.skipif(importlib.util.find_spec("uvicorn") is None, reason="needs the fork-matrix group")
def test_a_uvicorn_handler_sends_without_blocking_the_app_loop() -> None:
    _run(
        """
        import asyncio
        import uvicorn
        from cmpnd_ingest.exporter_http import BatchExporter

        server = IngestServer()
        exporter = BatchExporter(Config(endpoint=server.url))
        exporter.start()

        async def app(scope, receive, send):
            if scope["type"] != "http":
                return
            exporter.export_span(Span("t-uvicorn"))
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        async def main():
            config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning", lifespan="off")
            web = uvicorn.Server(config)
            task = asyncio.create_task(web.serve())
            while not web.started:
                await asyncio.sleep(0.01)
            port = web.servers[0].sockets[0].getsockname()[1]
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(b"GET / HTTP/1.1\\r\\nHost: x\\r\\nConnection: close\\r\\n\\r\\n")
            await writer.drain()
            await reader.read()
            web.should_exit = True
            await task

        asyncio.run(main())
        assert exporter.flush(5.0)
        assert server.wait_for(1)
        """
    )


_GUNICORN_APP = """
from cmpnd_ingest.exporter_http import BatchExporter
exporter = BatchExporter(Config(endpoint=os.environ["INGEST_URL"]))
exporter.start()
exporter.export_span(Span("t-master"))


def app(environ, start_response):
    exporter.export_span(Span(f"t-worker-{os.getpid()}"))
    exporter.flush(5.0)
    # A sync worker serves one request at a time, so concurrent requests reach both.
    time.sleep(0.2)
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [str(os.getpid()).encode()]
"""


@needs_fork
@pytest.mark.skipif(importlib.util.find_spec("gunicorn") is None, reason="needs the fork-matrix group")
def test_gunicorn_preload_workers_each_send() -> None:
    """The master configures and records before it forks its workers."""
    _run(
        """
        import signal, socket, subprocess, tempfile, urllib.request

        server = IngestServer()
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "app.py"), "w") as handle:
            handle.write(sys.argv[1])
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        env = dict(os.environ, INGEST_URL=server.url)
        master = subprocess.Popen(
            [sys.executable, "-m", "gunicorn", "--preload", "-w", "2", "-b", f"127.0.0.1:{port}", "app:app"],
            cwd=folder, env=env,
        )
        try:
            pids = set()

            def ask():
                try:
                    pids.add(urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5).read())
                except OSError:
                    time.sleep(0.1)

            deadline = time.monotonic() + 30
            while len(pids) < 2 and time.monotonic() < deadline:
                askers = [threading.Thread(target=ask) for _ in range(4)]
                for asker in askers:
                    asker.start()
                for asker in askers:
                    asker.join()
            assert len(pids) == 2, pids
            assert server.wait_for(3)
        finally:
            master.send_signal(signal.SIGTERM)
            master.wait(10)
        """,
        args=(_fresh_interpreter.PRELUDE + _GUNICORN_APP,),
    )


_CELERY_TASKS = """
from celery import Celery
from cmpnd_ingest.exporter_http import BatchExporter

app = Celery("tasks", broker="filesystem://", backend="cache+memory://")
app.conf.broker_transport_options = {
    "data_folder_in": os.environ["BROKER_DIR"],
    "data_folder_out": os.environ["BROKER_DIR"],
}
exporter = BatchExporter(Config(endpoint=os.environ["INGEST_URL"]))
exporter.start()


@app.task
def record():
    exporter.export_span(Span(f"t-task-{os.getpid()}"))
    return exporter.flush(5.0)
"""


@needs_fork
@pytest.mark.skipif(importlib.util.find_spec("celery") is None, reason="needs the fork-matrix group")
def test_a_celery_prefork_task_sends() -> None:
    _run(
        """
        import subprocess, tempfile

        server = IngestServer()
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "tasks.py"), "w") as handle:
            handle.write(sys.argv[1])
        broker = tempfile.mkdtemp()
        env = dict(os.environ, INGEST_URL=server.url, BROKER_DIR=broker, PYTHONPATH=folder)
        worker = subprocess.Popen(
            [sys.executable, "-m", "celery", "-A", "tasks", "worker", "-P", "prefork", "-c", "2", "--loglevel=WARNING"],
            cwd=folder, env=env,
        )
        try:
            enqueue = "import tasks; tasks.record.delay()"
            subprocess.run([sys.executable, "-c", enqueue], cwd=folder, env=env, check=True)
            assert server.wait_for(1, timeout=30)
        finally:
            worker.terminate()
            worker.wait(15)
        """,
        args=(_fresh_interpreter.PRELUDE + _CELERY_TASKS,),
    )


# What another thread of the parent holds at the fork, and what the child then calls.
_HELD_AT_THE_FORK = {
    "the lane's stats lock": ("exporter._stats_lock", "exporter.failure_summary(); exporter.log_drop_summary()"),
    "the exporter registry's lock": ("cmpnd.exporter._exporter_lock", "cmpnd.exporter.ensure_exporter_started()"),
    "the exporter pool's lock": (
        "cmpnd._exporter_pool._pool_lock",
        "cmpnd._exporter_pool.ensure_exporter_started(config)",
    ),
    "the process's queue budget lock": (
        "exporter_http.queue_budget.current()._lock",
        "exporter.export_span(Span('t-child'))",
    ),
    "the lane's byte count lock": ("exporter._bytes.lock", "exporter.export_span(Span('t-child')); exporter.health()"),
    "the configuration's lock": (
        "cmpnd.configuration._config_lock",
        "cmpnd.configure(api_key='k3', endpoint=server.url)",
    ),
    "the dropped label report's lock": (
        "cmpnd.labels._dropped_lock",
        "cmpnd.labels.report_dropped(['cmpnd.child'], user_keys=['cmpnd.child'])",
    ),
    "the callback's root trace lock": ("callback._root_trace_id_lock", "callback._next_root_trace_id()"),
    "the eval handler's metric failure lock": (
        "callback._eval_handler._metric_failures_lock",
        "callback._eval_handler._wrap_instance_metric('c', graded, {}); graded.call_metric()",
    ),
    # The parent holds a start back for its trace, so the child's finalize and full
    # trace reach the lock that guards the held starts.
    "the lane's held-start lock": (
        "(exporter.export_trace_start(Start('t-held')), exporter._open_starts_lock)[1]",
        "exporter.export_trace_finalize(Trace('t-held', streaming=True)); "
        "exporter.export_trace(Trace('t-held')); "
        "exporter.export_trace_start(Start('t-child'))",
    ),
    "the TLS context's lock": (
        "exporter_http.network.process_local.lock('network.ssl_context')",
        "exporter_http.network._context = None; exporter_http.network.ssl_context(exporter_http.network.settings())",
    ),
}


@needs_fork
@pytest.mark.parametrize("held", sorted(_HELD_AT_THE_FORK))
def test_a_forked_child_never_waits_on_a_lock_its_parent_held(held: str) -> None:
    """Another thread of the parent holds the lock when the parent forks. The child's
    call must return rather than wait for ever on a lock no thread of it releases."""
    lock, call = _HELD_AT_THE_FORK[held]
    _run(
        f"""
        import signal
        import cmpnd, cmpnd.exporter, cmpnd._exporter_pool, cmpnd.configuration, cmpnd.labels
        from cmpnd_ingest import exporter_http
        from cmpnd.configuration import Config as SdkConfig

        server = IngestServer()
        cmpnd.configure(api_key="k", endpoint=server.url)
        config = SdkConfig(api_key="k2", endpoint=server.url)
        exporter = exporter_http.BatchExporter(Config(endpoint=server.url))
        callback = cmpnd.CmpndCallback()

        class Graded:
            def metric(self, example, prediction):
                raise ValueError("a failing metric")

            def call_metric(self):
                try:
                    self.metric(object(), object())
                except ValueError:
                    pass

        graded = Graded()

        held = {lock}
        taken, never = threading.Event(), threading.Event()

        def hold():
            with held:
                taken.set()
                never.wait()

        threading.Thread(target=hold, daemon=True).start()
        taken.wait()
        pid = os.fork()
        if pid == 0:
            signal.alarm(5)
            {call}
            os._exit(0)
        _, status = os.waitpid(pid, 0)
        assert os.waitstatus_to_exitcode(status) == 0, f"the child waited on its parent's lock: {{status}}"
        """,
    )


def test_a_flood_of_large_spans_against_a_hung_server_levels_off_at_the_byte_budget() -> None:
    """The server accepts connections and never answers, so nothing leaves. The count cap
    is out of reach, so only the byte budget bounds what the process holds: the accounted
    bytes stay within it, and memory stops growing once it is full."""
    out = _run(
        """
        import resource, socket
        from cmpnd_ingest.exporter_http import BatchExporter
        try:
            from cmpnd_ingest.queue_budget import current as budget
        except ImportError:  # a negative control's tree, which has no budget
            budget = None

        hung = socket.socket()
        hung.bind(("127.0.0.1", 0))
        hung.listen(512)

        @dataclass
        class Budgeted(Config):
            max_queue_bytes: int = 16 * 1024 * 1024

        exporter = BatchExporter(Budgeted(endpoint=f"http://127.0.0.1:{hung.getsockname()[1]}", max_queue_size=100_000))
        exporter.start()

        def Large(trace):
            return Span(trace, inputs=os.urandom(32 * 1024).hex())

        def peak_mb():
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            return peak / 2**20 if sys.platform == "darwin" else peak / 2**10

        def flood(count):
            for i in range(count):
                exporter.export_span(Large(f"t-{i % 4}"))
            time.sleep(0.5)

        flood(1000)
        full = peak_mb()
        flood(3000)
        grown = peak_mb() - full
        health = exporter.health()
        held = budget().held if budget else -1
        accounted = getattr(health, "queued_bytes", 0) + getattr(health, "in_flight_bytes", 0)
        print(0 <= held <= 16 * 2**20, held == accounted,
              health.dropped_by_reason.get("queue_bytes_full", 0) > 3000, grown < 40, round(grown))
        sys.stdout.flush()
        os._exit(0)
        """
    )
    within, consistent, shed, level, grown = out.split()
    assert level == "True", f"memory grew {grown} MB past a full budget"
    assert (within, consistent, shed) == ("True", "True", "True")


def test_a_backlog_drains_at_the_lanes_post_rate_when_the_server_recovers() -> None:
    """Records queued during an outage go out no faster than the lane's posts allow, so a
    recovering server sees the same concurrency it always does, never a burst."""
    out = _run(
        """
        from cmpnd_ingest.exporter_http import BatchExporter

        gate = threading.Event()
        lock = threading.Lock()
        active = [0, 0, 0]  # now, most at once, requests

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                with lock:
                    active[0] += 1
                    active[1] = max(active[1], active[0])
                    active[2] += 1
                gate.wait()
                time.sleep(0.01)
                with lock:
                    active[0] -= 1
                body = b'{"status": "ok"}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        exporter = BatchExporter(Config(endpoint=f"http://127.0.0.1:{httpd.server_address[1]}", max_queue_size=10_000))
        exporter.start()
        for i in range(600):
            exporter.export_span(Span(f"t-{i % 200}"))
        time.sleep(1.0)
        gate.set()
        print(exporter.flush(60.0), active[1], active[2], Config.max_export_workers)
        """
    )
    flushed, most, requests, workers = out.split()
    assert flushed == "True"
    assert int(requests) >= 200, "each trace's spans go in a request of their own"
    assert int(most) <= int(workers), f"{most} requests at once, past the lane's {workers} posts"


@pytest.mark.skipif(importlib.util.find_spec("gevent") is None, reason="needs the fork-matrix group")
def test_a_tls_context_built_before_gevent_patches_ssl_is_rebuilt() -> None:
    """A gevent worker patches ``ssl`` after the master built the context. A context of the
    stdlib's class makes anyio hand the TLS work to a thread of the hub, which nothing runs."""
    out = _run(
        """
        from cmpnd_ingest import network

        before = network.ssl_context(network.settings())
        from gevent import monkey

        monkey.patch_all()
        import ssl

        after = network.ssl_context(network.settings())
        kept = after is network.ssl_context(network.settings())
        print(type(before) is not ssl.SSLContext, type(after) is ssl.SSLContext, kept)
        """
    )
    assert out.split() == ["True", "True", "True"]


@needs_fork
@pytest.mark.skipif(
    importlib.util.find_spec("gunicorn") is None or importlib.util.find_spec("gevent") is None,
    reason="needs the fork-matrix group",
)
def test_gunicorn_gevent_preload_workers_each_send_over_https(tmp_path) -> None:
    """The master builds the TLS context before it forks, and each gevent worker patches
    ``ssl`` after. Each worker's trace reaches an HTTPS server."""
    tls = _fresh_interpreter.loopback_certificate(str(tmp_path))
    if tls is None:
        pytest.skip("needs the openssl command")
    _run(
        """
        import signal, socket, subprocess, tempfile, urllib.request

        server = IngestServer(tls=(sys.argv[2], sys.argv[3]))
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "app.py"), "w") as handle:
            handle.write(sys.argv[1])
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        env = dict(os.environ, INGEST_URL=server.url, SSL_CERT_FILE=sys.argv[2])
        master = subprocess.Popen(
            [sys.executable, "-m", "gunicorn", "--preload", "-w", "2", "-k", "gevent",
             "-b", f"127.0.0.1:{port}", "app:app"],
            cwd=folder, env=env,
        )
        try:
            pids = set()
            deadline = time.monotonic() + 30
            while len(pids) < 2 and time.monotonic() < deadline:
                try:
                    pids.add(urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10).read().decode())
                except OSError:
                    time.sleep(0.1)
            assert pids, "no worker answered"
            for pid in pids:
                assert server.wait_for(1, timeout=10, prefix=f"/api/v1/traces/t-worker-{pid}/"), (pid, server.paths)
        finally:
            master.send_signal(signal.SIGTERM)
            master.wait(10)
        """,
        args=(_fresh_interpreter.PRELUDE + _GUNICORN_APP, *tls),
    )


@needs_fork
@pytest.mark.parametrize(
    "call", ["cmpnd.configure(api_key='k', endpoint=sys.argv[1])", "cmpnd.Client(api_key='k', endpoint=sys.argv[1])"]
)
def test_a_forked_child_that_configures_first_never_reads_the_system_proxy_settings(call: str) -> None:
    """The parent imports cmpnd, starts a thread and forks before it configures, as a
    Celery ``worker_process_init`` handler does. On macOS the system proxy settings come
    from CoreFoundation, which aborts in such a child, so the child reads the environment's.
    The environment names a proxy, which urllib prefers to the system's, so skipping the
    system settings changes nothing and the child says nothing of them."""
    out = _run(
        f"""
        import urllib.request, warnings
        import cmpnd

        parent = os.getpid()
        threading.Thread(target=lambda: time.sleep(60), daemon=True).start()
        real = urllib.request.getproxies

        def system_proxies():
            if os.getpid() != parent:
                os._exit(3)
            return real()

        urllib.request.getproxies = system_proxies
        os.environ["HTTPS_PROXY"] = "http://proxy.test:3128"
        pid = os.fork()
        if pid == 0:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                {call}
            from cmpnd_ingest import network
            said = any("system proxy settings" in str(w.message) for w in caught)
            proxied = network.settings().proxies.get("https://") == "http://proxy.test:3128"
            os._exit(0 if proxied and not said else 4)
        _, status = os.waitpid(pid, 0)
        print(os.waitstatus_to_exitcode(status))
        """,
        args=("http://127.0.0.1:9",),
    )
    # 3: the child read the system proxy settings. 4: it lost the environment's, or warned.
    assert out.strip() == "0"


def test_the_exit_flush_holds_the_interpreter_for_one_deadline_across_both_hooks() -> None:
    """Both exit hooks run at a normal exit. When the first runs out of time against a
    server that never answers, records are still in flight, and the second must wait only
    for what is left of the same deadline."""
    started = time.monotonic()
    _run(
        """
        import socket
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        sender.EXIT_FLUSH_SECONDS = 2.0
        hung = socket.socket()
        hung.bind(("127.0.0.1", 0))
        hung.listen(16)
        exporter = BatchExporter(Config(endpoint=f"http://127.0.0.1:{hung.getsockname()[1]}"))
        exporter.start()
        exporter.export_span(Span("t-exit"))
        """
    )
    elapsed = time.monotonic() - started
    assert elapsed < 3.8, f"the exit took {elapsed:.1f}s against a 2s exit deadline"


def test_records_the_exit_flush_could_not_send_are_reported() -> None:
    """Past the exit deadline, what the process still holds may never leave it. The exit
    says how many records and bytes were queued or still sending, once, from the last
    exit hook, rather than losing them unreported. Here every record is still sending
    to a server that never answers."""
    result = _fresh_interpreter.run(
        """
        import socket
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        sender.EXIT_FLUSH_SECONDS = 1.0
        hung = socket.socket()
        hung.bind(("127.0.0.1", 0))
        hung.listen(16)
        exporter = BatchExporter(Config(endpoint=f"http://127.0.0.1:{hung.getsockname()[1]}"))
        exporter.start()
        for _ in range(60):
            exporter.export_span(Span("t-exit"))
        # threading's hook, which runs before the interpreter joins non-daemon threads.
        sender._flush_at_exit(os.getpid(), False)
        print("threading hook done", file=sys.stderr, flush=True)
        """
    )
    assert result.returncode == 0, result.stderr[-4000:]
    line = "cmpnd: the exit flush ran out of time after 1s."
    assert result.stderr.count(line) == 1, result.stderr[-4000:]
    assert result.stderr.index("threading hook done") < result.stderr.index(line), "the threading hook reported"
    assert "of 60 records" in result.stderr, result.stderr[-4000:]


_UVICORN_LIFESPAN_APP = """
from cmpnd_ingest import sender
from cmpnd_ingest.exporter_http import BatchExporter

exporter = BatchExporter(Config(endpoint=os.environ["INGEST_URL"], flush_interval_seconds=60.0))
exporter.start()


async def app(scope, receive, send):
    if scope["type"] == "lifespan":
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                if os.environ.get("FLUSH_AT_SHUTDOWN"):
                    sender.flush(5.0)
                await send({"type": "lifespan.shutdown.complete"})
                return
    exporter.export_span(Span(f"t-worker-{os.getpid()}"))
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": str(os.getpid()).encode()})
"""


@needs_fork
@pytest.mark.skipif(importlib.util.find_spec("uvicorn") is None, reason="needs the fork-matrix group")
@pytest.mark.parametrize("flush_at_shutdown", [True, False])
def test_uvicorn_workers_send_only_when_the_lifespan_shutdown_flushes(flush_at_shutdown: bool) -> None:
    """uvicorn re-raises SIGTERM once it has shut down, so a worker exits by the signal
    and runs no exit hook. Its records go out only if the app's lifespan shutdown flushes,
    as the README shows. The control pins why the README asks for it."""
    out = _run(
        """
        import signal, socket, subprocess, tempfile, urllib.request

        server = IngestServer()
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "app.py"), "w") as handle:
            handle.write(sys.argv[1])
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        env = dict(os.environ, INGEST_URL=server.url)
        if sys.argv[2] == "True":
            env["FLUSH_AT_SHUTDOWN"] = "1"
        master = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app:app", "--workers", "2", "--port", str(port),
             "--log-level", "warning"],
            cwd=folder, env=env,
        )
        answered = 0
        deadline = time.monotonic() + 30
        while answered < 6 and time.monotonic() < deadline:
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5).read()
                answered += 1
            except OSError:
                time.sleep(0.1)
        master.send_signal(signal.SIGTERM)
        master.wait(20)
        time.sleep(0.5)
        print(answered, sum(1 for path in server.paths if path.endswith("/spans")))
        """,
        args=(_fresh_interpreter.PRELUDE + _UVICORN_LIFESPAN_APP, str(flush_at_shutdown)),
    )
    answered, arrived = (int(value) for value in out.split())
    assert answered == 6
    if flush_at_shutdown:
        assert arrived >= 1, "the lifespan flush sent nothing"
    else:
        assert arrived == 0, "a worker now sends at SIGTERM without the flush; the README's advice may be stale"


def test_a_thread_that_outlives_main_still_gets_its_records_flushed() -> None:
    """threading's exit hook flushes before the interpreter joins non-daemon threads,
    and the atexit flush runs after they finish. A thread that records past the
    first flush gets the time the first flush did not spend, not what is left of a
    deadline counted from it."""
    result = _fresh_interpreter.run(
        """
        import atexit
        from cmpnd_ingest import sender
        from cmpnd_ingest.exporter_http import BatchExporter

        sender.EXIT_FLUSH_SECONDS = 1.0
        server = IngestServer()
        # Registered before the SDK's own exit flush, so it runs after it.
        atexit.register(lambda: print(sum(1 for p in server.paths if p.endswith("/spans"))))
        exporter = BatchExporter(Config(endpoint=server.url, flush_interval_seconds=60.0))
        exporter.start()
        exporter.export_span(Span("t-main"))

        def late():
            time.sleep(1.5)
            exporter.export_span(Span("t-late"))

        threading.Thread(target=late).start()
        """
    )
    assert result.returncode == 0, result.stderr[-4000:]
    assert result.stdout.strip() == "2", "the late thread's span was left unsent at exit"
    assert "exit flush ran out of time" not in result.stderr, "a drained exit reported records as unsent"


@needs_fork
def test_a_forked_child_that_lets_go_of_an_inherited_lane_never_takes_the_parents_budget_lock() -> None:
    """The finalizer that returns a dropped lane's bytes to the budget is inherited by a
    forked child, where the budget and its lock are the parent's. A parent thread held
    that lock at the fork, so the child blocked for good when it let go of the lane."""
    out = _run(
        """
        import gc, signal
        from cmpnd_ingest import queue_budget
        from cmpnd_ingest.exporter_http import BatchExporter

        exporter = BatchExporter(Config(endpoint="http://127.0.0.1:9"))
        exporter.export_span(Span("t-parent"))
        budget = queue_budget.current()
        holding = threading.Event()

        def hold_the_budget_lock():
            with budget._lock:
                holding.set()
                time.sleep(3)

        threading.Thread(target=hold_the_budget_lock, daemon=True).start()
        holding.wait()
        pid = os.fork()
        if pid == 0:
            signal.alarm(2)
            del exporter
            gc.collect()
            os._exit(0)
        _, status = os.waitpid(pid, 0)
        print("blocked" if os.WIFSIGNALED(status) else "exit %d" % os.WEXITSTATUS(status))
        """
    )
    assert out.strip() == "exit 0"


def test_the_exit_flush_logs_each_lanes_final_drop_summary() -> None:
    """The drop summary logs at most once per window, so the drops after the first
    line went unreported when the process exited without a shutdown."""
    out = _run(
        """
        import logging
        from cmpnd_ingest.exporter_http import BatchExporter

        logging.basicConfig(level=logging.WARNING, stream=sys.stdout, format="%(message)s")
        server = IngestServer()
        exporter = BatchExporter(Config(endpoint=server.url, max_queue_size=1, flush_interval_seconds=60.0))
        exporter.start()
        for _ in range(50):
            exporter.export_span(Span("t-exit"))
        """
    )
    summaries = [line for line in out.splitlines() if line.startswith("cmpnd: shed")]
    assert summaries and "shed 49 records" in summaries[-1], out


def test_a_backlog_of_finished_traces_drains_with_a_fixed_overhead() -> None:
    """A batch deep-copied every finished trace it took, then serialized and compressed
    all of them before its first request, so draining a backlog held copies that grew
    with it. It now shares the sealed traces and encodes one body at a time, at most
    max_export_workers ahead of the requests, so what the drain adds is a fixed amount,
    bounded as for one trace's spans.

    The server discards each body unread, so its own buffers stay out of the measure."""
    out = _run(
        """
        import random, tracemalloc
        from cmpnd_ingest import exporter_http
        from cmpnd_ingest.bodies import SealedBody, completed_trace_body
        from cmpnd_ingest.exporter_http import BatchExporter

        class Discard(BaseHTTPRequestHandler):
            def do_POST(self):
                remaining = int(self.headers.get("Content-Length") or 0)
                while remaining:
                    remaining -= len(self.rfile.read(min(remaining, 16384)))
                body = b'{"status": "ok"}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        httpd = _LoopbackServer(("127.0.0.1", 0), Discard)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        exporter_http._REQUEST_BYTES = 256 * 1024
        config = Config(
            endpoint=f"http://127.0.0.1:{httpd.server_address[1]}",
            batch_size=100000,
            flush_interval_seconds=600.0,
            max_queue_size=100000,
        )
        exporter = BatchExporter(config)
        exporter.start()
        exporter.export_span(Span("warm"))
        assert exporter.flush(5.0)
        words = ["%x" % random.getrandbits(32) for _ in range(2000)]
        traces = []
        for i in range(600):
            text = " ".join(random.choice(words) for _ in range(1500))
            span = Span(f"t{i}", inputs={"x": text})
            traces.append(SealedBody(completed_trace_body(Trace(f"t{i}", [span]))))
        tracemalloc.start()
        # Queued before the lane drains them, as a backlog an outage left.
        for trace in traces:
            exporter._lifecycle_queue.put_nowait(exporter_http.ExportItem("trace", trace, 0.0))
        del traces
        before, _ = tracemalloc.get_traced_memory()
        tracemalloc.reset_peak()
        exporter._wake_task()
        assert exporter.flush(30.0)
        _, peak = tracemalloc.get_traced_memory()
        print(peak - before, exporter_http._REQUEST_BYTES, config.max_export_workers)
        """,
        timeout=120.0,
    )
    extra, request_bytes, workers = (int(value) for value in out.split())
    # As for one trace's spans: the bodies encoded ahead of their requests and the one
    # being encoded, one encoding's copies of its body, and the HTTP stack's slack.
    bound = request_bytes * (workers + 1) + request_bytes * 4 + 4 * 1024 * 1024
    assert extra < bound, f"draining 8 MiB of traces held {extra / 2**20:.2f} MiB beside them, over {bound / 2**20:.2f}"


def test_a_one_trace_backlog_drains_with_a_fixed_overhead() -> None:
    """A job deep-copied every span of the trace, then serialized and compressed every
    body before its first request, so draining one trace's backlog held copies that grew
    with the backlog. It now shares the sealed spans and encodes one body at a time, at
    most max_export_workers ahead of the requests, so what the drain adds is a fixed
    amount: the encoded bodies, the copies one encoding makes, and a slack.

    The server discards each body unread, so its own buffers stay out of the measure."""
    out = _run(
        """
        import random, tracemalloc
        from cmpnd_ingest import exporter_http
        from cmpnd_ingest.exporter_http import BatchExporter

        class Discard(BaseHTTPRequestHandler):
            def do_POST(self):
                remaining = int(self.headers.get("Content-Length") or 0)
                while remaining:
                    remaining -= len(self.rfile.read(min(remaining, 16384)))
                body = b'{"status": "ok"}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        httpd = _LoopbackServer(("127.0.0.1", 0), Discard)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        exporter_http._REQUEST_BYTES = 256 * 1024
        config = Config(
            endpoint=f"http://127.0.0.1:{httpd.server_address[1]}",
            batch_size=100000,
            flush_interval_seconds=600.0,
            max_queue_size=100000,
        )
        exporter = BatchExporter(config)
        exporter.start()
        exporter.export_span(Span("warm"))
        assert exporter.flush(5.0)
        words = ["%x" % random.getrandbits(32) for _ in range(2000)]
        tracemalloc.start()
        for i in range(600):
            text = " ".join(random.choice(words) for _ in range(1500))
            exporter.export_span(Span("t-backlog", inputs={"x": text}))
        before, _ = tracemalloc.get_traced_memory()
        tracemalloc.reset_peak()
        assert exporter.flush(30.0)
        _, peak = tracemalloc.get_traced_memory()
        print(peak - before, exporter_http._REQUEST_BYTES, config.max_export_workers)
        """,
        timeout=120.0,
    )
    extra, request_bytes, workers = (int(value) for value in out.split())
    # The bodies encoded ahead of their requests, and the one being encoded.
    bodies = request_bytes * (workers + 1)
    # One encoding's copies of its body: the serialized spans, the joined text, its
    # UTF-8 bytes and the compressor's output.
    encoding = request_bytes * 4
    # The HTTP stack's buffers, the server's threads and the allocator. They measured
    # under 1 MiB on macOS and about 2 MiB on Linux with Python 3.15. 4 MiB covers both
    # and keeps the bound, 5.75 MiB, about half of the 11.2 MiB the transport held when
    # it copied the backlog, so that regression still fails.
    slack = 4 * 1024 * 1024
    bound = bodies + encoding + slack
    assert extra < bound, f"draining 8 MiB of spans held {extra / 2**20:.2f} MiB beside them, over {bound / 2**20:.2f}"
