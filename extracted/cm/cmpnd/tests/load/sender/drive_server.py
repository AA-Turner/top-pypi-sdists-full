"""Start a server command, fire N concurrent requests, SIGTERM it, and report.

usage: python -m tests.load.sender.drive_server PORT N -- SERVER COMMAND...

``WARM`` requests run first, followed by an 8 s pause, so the sender is idle when the
burst starts. ``PAUSE`` seconds pass between the burst and the SIGTERM. The server is
stopped however the requests end, and its output goes to a file, so a chatty server
never blocks on a full pipe.
"""

from __future__ import annotations

import collections
import concurrent.futures
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx

port, n = int(sys.argv[1]), int(sys.argv[2])
command = sys.argv[sys.argv.index("--") + 1 :]
url = f"http://127.0.0.1:{port}/"


def warm_up(i: int) -> httpx.Response:
    return httpx.get(f"{url}?warm-{i}", timeout=60)


def hit(i: int) -> tuple[int, str]:
    response = httpx.get(f"{url}?{i}", timeout=60)
    return response.status_code, response.text.split()[0] if response.status_code == 200 else response.text[:80]


def wait_until_ready() -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            httpx.get(url + "?warm", timeout=5)
            return
        except httpx.HTTPError:
            time.sleep(0.3)
    raise SystemExit("server never answered")


def burst() -> tuple[collections.Counter[int], set[str], float]:
    warm = int(os.environ.get("WARM", "0"))
    if warm:
        with concurrent.futures.ThreadPoolExecutor(16) as pool:
            list(pool.map(warm_up, range(warm)))
        time.sleep(8)
    statuses: collections.Counter[int] = collections.Counter()
    pids: set[str] = set()
    began = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        for code, pid in pool.map(hit, range(n)):
            statuses[code] += 1
            pids.add(pid)
    took = time.monotonic() - began
    time.sleep(float(os.environ.get("PAUSE", "0")))
    return statuses, pids, took


def stop(server: subprocess.Popen[bytes]) -> float:
    """SIGTERM the server and wait for it, killing it after 60 s. Returns how long it took."""
    began = time.monotonic()
    server.send_signal(signal.SIGTERM)
    try:
        server.wait(timeout=60)
    except subprocess.TimeoutExpired:
        server.kill()
        server.wait()
        print("SERVER DID NOT EXIT within 60 s of SIGTERM")
    return time.monotonic() - began


with tempfile.TemporaryFile() as log:
    server = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
    try:
        wait_until_ready()
        statuses, pids, took = burst()
    except BaseException:
        # A server that failed to start, or broke under the burst, says why in its output.
        stop(server)
        log.seek(0)
        print(log.read().decode(errors="replace")[-3000:])
        raise
    shutdown = stop(server)
    log.seek(0)
    out = log.read().decode(errors="replace")
    print(f"{n} requests in {took:.1f}s: {dict(statuses)} on {len(pids)} workers; shutdown took {shutdown:.1f}s")
    markers = ("Warning", "Error", "Traceback", "cmpnd", "CRITICAL")
    noise = [line for line in out.splitlines() if any(marker in line for marker in markers)]
    print("\n".join(noise[-15:]))
