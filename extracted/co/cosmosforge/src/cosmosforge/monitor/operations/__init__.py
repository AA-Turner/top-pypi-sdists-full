"""Collect deployment and queue health independently of browser requests."""

import json
import os
import re
import shlex
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

import psycopg

from .. import source

LOOPBACK = build_opener(ProxyHandler({}))
ENDPOINT = re.compile(r"^\s*server\s+127\.0\.0\.1:(\d{1,5})(?=\s|;)")
VERSION = re.compile(r'^__version__\s*=\s*["\']([\w.+-]+)["\']', re.M)
WORKER_SETTINGS = {"PYTHONPATH", "COSMOSFORGE_WORKER_GENERATION"}


def readiness(port, role):
    started = time.monotonic()
    try:
        with LOOPBACK.open(f"http://127.0.0.1:{port}/readyz", timeout=2) as response:
            data = json.loads(response.read(4096))
        if data.get("role") != role:
            return {"state": "Role mismatch"}
        if data.get("ok") is not True or not isinstance(data.get("version"), str):
            return {"state": "Invalid readiness response"}
    except (OSError, ValueError, AttributeError):
        return {"state": "Unavailable"}
    return {"state": "Ready", "version": data["version"][:80],
            "probe_ms": round((time.monotonic() - started) * 1000)}


def api_instances(proxy_dir, filename, role):
    if proxy_dir is None:
        return []
    try:
        upstreams = (proxy_dir / filename).read_text().splitlines()
    except OSError:
        return []
    instances = []
    for line in upstreams:
        match = ENDPOINT.match(line)
        if match and len(instances) < 4:
            port = int(match[1])
            instances.append({"port": port, "backup": "backup" in line.rstrip(";").split(),
                              **readiness(port, role)})
    return instances


def launcher_settings(process):
    # A worker launched with sg can deny access to /proc/PID/environ even to
    # its own UID. Read the operator's literal exports from the live launcher.
    parent = next(line.split()[1] for line in (process / "status").read_text().splitlines()
                  if line.startswith("PPid:"))
    argv = (process.parent / parent / "cmdline").read_bytes().split(b"\0")
    if Path(os.fsdecode(argv[0])).name != "sg" or argv[2] != b"-c":
        return {}
    command = shlex.split(os.fsdecode(argv[3]))
    if len(command) != 4 or command[:2] != ["exec", "/bin/bash"] or command[3] != "worker":
        return {}
    launcher = Path(command[2])
    if not launcher.is_absolute() or launcher.stat().st_uid != os.getuid():
        return {}
    values = {}
    for line in launcher.read_text().splitlines():
        name, _, text = line.strip().removeprefix("export ").partition("=")
        if name in WORKER_SETTINGS:
            words = shlex.split(text, comments=True)
            if len(words) == 1 and "$" not in words[0] and "`" not in words[0]:
                values[name] = words[0]
    return values


def worker_settings(process):
    try:
        fields = {}
        for item in (process / "environ").read_bytes().split(b"\0"):
            key, _, value = item.partition(b"=")
            name = os.fsdecode(key)
            if name in WORKER_SETTINGS:
                fields[name] = os.fsdecode(value)
        fields.setdefault("COSMOSFORGE_WORKER_GENERATION", "default")
        return fields
    except PermissionError:
        try:
            return launcher_settings(process)
        except (OSError, ValueError, IndexError, StopIteration):
            return {}


def worker_processes():
    workers = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            args = (entry / "cmdline").read_bytes().split(b"\0")
            module = b"cosmosforge.server.cli"
            if b"worker" not in args or not (module in args or args[0].endswith(b"/cf-server")):
                continue
            fields = worker_settings(entry)
            version = None
            for path in fields.get("PYTHONPATH", "").split(os.pathsep):
                if not Path(path).is_absolute():
                    continue
                try:
                    match = VERSION.search((Path(path) / "cosmosforge" / "__init__.py").read_text())
                except OSError:
                    continue
                if match:
                    version = match[1]
                    break
            workers.append({"pid": int(entry.name), "version": version,
                            "generation": fields.get("COSMOSFORGE_WORKER_GENERATION")})
        except (OSError, ValueError):
            continue
    return sorted(workers, key=lambda worker: worker["pid"])


def queue_health(dsn):
    started = time.monotonic()
    with source.queue(dsn) as db:
        row = db.execute("""
            SELECT count(*) FILTER (WHERE state = 'running' AND lease_expires_at < now()) AS expired_leases,
                   count(*) FILTER (WHERE state = 'running' AND cancel_requested) AS cancelling
            FROM cf_jobs WHERE state = 'running'
        """).fetchone()
        try:
            dispatch = db.execute("SELECT generation FROM cf_worker_dispatch WHERE id=1").fetchone()
        except (psycopg.errors.InsufficientPrivilege, psycopg.errors.UndefinedTable):
            dispatch = None
        waits = db.execute("""
            SELECT settings->>'capacity_wait' AS reason, count(*) AS jobs
            FROM cf_jobs WHERE state = 'queued'
                AND settings->>'capacity_wait' IN ('nodes', 'quota', 'reserved', 'builder')
            GROUP BY 1 ORDER BY 1
        """).fetchall()
    return {"state": "Ready", "probe_ms": round((time.monotonic() - started) * 1000),
            "active_generation": dispatch["generation"] if dispatch else None,
            "capacity_waits": waits, **row}


def collect(dsn, proxy_dir, release):
    try:
        database = queue_health(dsn)
    except psycopg.Error:
        database = {"state": "Unavailable"}
    return {
        "reader": api_instances(proxy_dir, "read-upstream.inc", "reader"),
        "writer": api_instances(proxy_dir, "upstream.inc", "writer"),
        "workers": worker_processes(),
        "database": database,
        "monitor": {"release": release, "state": "Ready"},
    }
