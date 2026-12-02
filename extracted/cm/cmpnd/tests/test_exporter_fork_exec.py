"""A process that forks and execs must not die because the exporter is loaded.

Libraries fork all the time to run another program: subprocess helpers, ``pty``,
``multiprocessing`` and a user's own ``os.fork``. Between the fork and the exec the
child may run nothing that is unsafe after a fork. On macOS that rules out
CoreFoundation, which an ``httpx`` client reaches when it reads the system proxy
settings, and freeing a TLS context. So the SDK must run nothing in the child at
the fork: no thread, no client, and no freeing of the clients its parent uses.

The scenario runs in a fresh interpreter, so the suite's own threads cannot crash
the child for a reason this test does not cover.
"""

from __future__ import annotations

import os
import shutil

import pytest

from tests import _fresh_interpreter

_TRUE = shutil.which("true") or "/usr/bin/true"

# Several exporters send a record each, so their clients exist and have been used.
# A spare thread keeps reading the proxy settings while the fork happens. The child
# checks what the fork left it, then execs `true`. Its exit code names the first
# thing that went wrong.
_SCRIPT = f"""
import gc, urllib.request, weakref

import httpx
from cmpnd_ingest.exporter_http import BatchExporter

server = IngestServer()
exporters = [BatchExporter(Config(endpoint=server.url, api_key=f"key-{{n}}")) for n in range(4)]
for exporter in exporters:
    exporter.start()
    exporter.export_span(Span("t-parent"))
    exporter._sync_http_client()
if not server.wait_for(len(exporters)):
    sys.exit("the parent's records never arrived")

clients = [o for o in gc.get_objects() if isinstance(o, (httpx.Client, httpx.AsyncClient))]
if not clients:
    sys.exit("the parent built no clients to check")
inherited = [weakref.ref(c) for c in clients]
del clients

stop = threading.Event()

def read_proxies():
    while not stop.is_set():
        urllib.request.getproxies()

threading.Thread(target=read_proxies, daemon=True).start()

pid = os.fork()
if pid == 0:
    if threading.active_count() != 1:
        os._exit(3)
    if any(ref() is None for ref in inherited):
        os._exit(4)
    if any(ref().is_closed for ref in inherited):
        os._exit(5)
    os.execv({_TRUE!r}, [{_TRUE!r}])

_, status = os.waitpid(pid, 0)
stop.set()
code = os.waitstatus_to_exitcode(status)
if code != 0:
    sys.exit(f"child exit {{code}}")
"""

_EXIT_MEANINGS = {
    3: "the fork started a thread in the child",
    4: "the fork freed a client the parent owns",
    5: "the fork closed a client the parent owns",
    -11: "the child segfaulted before its exec",
    -6: "the child aborted before its exec",
}


@pytest.mark.skipif(not hasattr(os, "fork"), reason="needs os.fork")
def test_a_child_forked_beside_running_exporters_execs_cleanly() -> None:
    result = _fresh_interpreter.run(_SCRIPT)
    detail = result.stderr.strip()
    for code, meaning in _EXIT_MEANINGS.items():
        if detail.endswith(f"child exit {code}"):
            detail = f"{meaning} ({detail})"
    assert result.returncode == 0, detail
