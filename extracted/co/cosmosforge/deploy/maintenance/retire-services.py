#!/usr/bin/env python3
"""Stop explicitly registered CosmosForge services after traffic and jobs drain."""

import argparse
import fcntl
import json
import os
import re
import shlex
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

import psycopg
from psycopg.conninfo import conninfo_to_dict

UNIT = re.compile(r"cosmosforge-(reader|writer|worker)-[\w@.-]+\.service", re.ASCII)
UPSTREAM = re.compile(r"server\s+127\.0\.0\.1:(\d+)\b[^;]*;")
PROXY_ROLES = {"reader": "read-upstream.inc", "writer": "upstream.inc"}


def output(*args, timeout=10):
    return subprocess.check_output(args, text=True, timeout=timeout)


def systemctl(*args):
    return output("systemctl", "--user", *args)


def process_environment(pid):
    path = f"/proc/{pid}/environ"
    try:
        content = Path(path).read_bytes()
    except PermissionError:
        # Docker-enabled workers use sg, which also changes /proc access checks.
        command = shlex.join(["/usr/bin/cat", path])
        content = subprocess.check_output(["sg", "docker", "-c", command], timeout=5)
    return dict(entry.split("=", 1) for entry in os.fsdecode(content).split("\0") if "=" in entry)


def readiness(port):
    with urlopen(f"http://127.0.0.1:{port}/readyz", timeout=3) as response:
        return json.load(response)


def gateway(proxy, ingress):
    master = int((proxy / "nginx.pid").read_text())
    children = [line.split(None, 1) for line in
                output("ps", "--ppid", str(master), "-o", "pid=,args=").splitlines()]
    workers = [pid for pid, command in children if command == "nginx: worker process"]
    if not workers:
        raise ValueError("Nginx has no serving workers")
    if any("shutting down" in command for _, command in children):
        raise ValueError("previous Nginx workers are still draining")
    config_time = max((proxy / name).stat().st_mtime_ns
                      for name in (*PROXY_ROLES.values(), "cosmosforge.conf", "nginx.conf"))
    boot_time = time.time_ns() - time.clock_gettime_ns(time.CLOCK_BOOTTIME)
    ticks = os.sysconf("SC_CLK_TCK")
    for pid in workers:
        stat = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        started = boot_time + int(stat[19]) * 10**9 // ticks
        if started + 10**9 // ticks < config_time:
            raise ValueError("Nginx workers are older than the upstream configuration")
    active_ports = set()
    readers = set()
    versions = set()
    for role, filename in PROXY_ROLES.items():
        config = (proxy / filename).read_text()
        ports = {int(port) for port in UPSTREAM.findall(config)}
        if not ports or UPSTREAM.sub("", config).strip():
            raise ValueError(f"unrecognized {role} upstream configuration")
        active_ports.update(ports)
        for port in ports:
            status = readiness(port)
            if not status["ok"] or status["role"] != role:
                raise ValueError(f"{role} on port {port} is not ready")
            versions.add(status["version"])
            if role == "reader":
                readers.add(status["pid"])
    status = readiness(ingress)
    if len(versions) != 1 or not status["ok"] or status["pid"] not in readers:
        raise ValueError("ingress and upstreams do not agree on the live release")
    return active_ports


def service_processes(unit):
    result = systemctl("show", unit, "-p", "ActiveState", "-p", "ControlGroup",
                       "-p", "MainPID", "-p", "UnitFileState")
    properties = dict(line.split("=", 1) for line in result.splitlines())
    state = properties["ActiveState"]
    if state not in {"active", "inactive", "failed"}:
        raise ValueError("unit is transitioning")
    pids = set()
    if properties["ControlGroup"]:
        group = Path("/sys/fs/cgroup" + properties["ControlGroup"])
        for path in group.rglob("cgroup.procs"):
            pids.update(int(pid) for pid in path.read_text().split())
    if state != "active" and pids:
        raise ValueError("stopped unit still has cgroup processes")
    return properties, {
        pid: Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") for pid in pids
    }


def service_ready(unit, role, active_ports, db, database):
    properties, processes = service_processes(unit)
    if not processes and properties["ActiveState"] in {"inactive", "failed"}:
        return None, properties
    mode = b"worker" if role == "worker" else b"serve"
    matching = [pid for pid, args in processes.items() if
                b"cosmosforge.server.cli" in args and mode in args]
    if len(matching) != 1:
        raise ValueError("could not identify one CosmosForge service process")
    pid = matching[0]
    environment = process_environment(pid)
    if conninfo_to_dict(environment["COSMOSFORGE_DATABASE_URL"]) != database:
        raise ValueError("service uses a different database")
    if role == "worker":
        generation = environment.get("COSMOSFORGE_WORKER_GENERATION", "default")
        active = db.execute("SELECT generation FROM cf_worker_dispatch WHERE id=1").fetchone()[0]
        if generation == active:
            raise ValueError("worker generation is accepting jobs")
        count = db.execute(
            "SELECT count(*) FROM cf_jobs WHERE state IN ('running','cancelling') "
            "AND worker_host=%s AND worker_pid=ANY(%s)",
            (socket.gethostname(), list(processes)),
        ).fetchone()[0]
        if count:
            raise ValueError(f"{count} unfinished queue job(s)")
    else:
        args = processes[pid]
        if (b"--read-only" if role == "reader" else b"--api-only") not in args:
            raise ValueError("API role does not match its unit")
        port = int(args[args.index(b"--port") + 1])
        if port in active_ports:
            raise ValueError("API is still an Nginx upstream")
        sockets = output("ss", "-Htan", f"( sport = :{port} )")
        if any(line.split()[0] not in {"LISTEN", "TIME-WAIT"} for line in sockets.splitlines()):
            raise ValueError("API still has open connections")
        if role == "writer" and (count := readiness(port).get("active_requests", 0)):
            raise ValueError(f"writer still has {count} active request(s), including background work")
    if set(processes) - {pid, int(properties["MainPID"])}:
        raise ValueError("service still has child processes")
    return pid, properties


def update_state(state, units):
    temporary = state.with_suffix(".tmp")
    temporary.write_text("".join(f"{unit}\n" for unit in sorted(units)))
    temporary.replace(state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proxy", required=True, type=Path)
    parser.add_argument("--ingress", type=int, default=18080)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--register", nargs="+", metavar="UNIT")
    actions.add_argument("--forget", nargs="+", metavar="UNIT")
    actions.add_argument("--check", action="store_true")
    args = parser.parse_args()
    state = args.proxy / "retiring.units"
    with (args.proxy / "switch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        units = set(state.read_text().splitlines()) if state.exists() else set()
        requested = set(args.register or args.forget or ())
        if any(not UNIT.fullmatch(unit) for unit in units | requested):
            parser.error("expected CosmosForge reader, writer or worker service units")
        if requested:
            update_state(state, units | requested if args.register else units - requested)
            return
        if not units:
            return

        active_ports = gateway(args.proxy, args.ingress)
        dsn = os.environ["COSMOSFORGE_DATABASE_URL"]
        database = conninfo_to_dict(dsn)
        archive = args.proxy / "retired-unit-definitions"
        if not args.check:
            archive.mkdir(mode=0o700, exist_ok=True)
        with psycopg.connect(dsn, autocommit=True, options="-c default_transaction_read_only=on "
                              "-c statement_timeout=5000") as db:
            for unit in sorted(units):
                try:
                    pid, properties = service_ready(unit, UNIT.fullmatch(unit)[1],
                                                    active_ports, db, database)
                    if pid is None:
                        print(f"{unit} already stopped", flush=True)
                    elif args.check:
                        print(f"{unit} ready to retire", flush=True)
                    else:
                        (archive / unit).write_text(systemctl("cat", unit))
                        if properties["UnitFileState"] == "enabled-runtime":
                            systemctl("disable", "--runtime", unit)
                        elif properties["UnitFileState"] == "enabled":
                            systemctl("disable", unit)
                        systemctl("stop", "--no-block", unit)
                        print(f"{unit} stopping", flush=True)
                        continue
                except (OSError, ValueError, KeyError, psycopg.Error, subprocess.SubprocessError) as error:
                    print(f"{unit} waiting — {error}", flush=True)
                    continue
                if not args.check:
                    update_state(state, set(state.read_text().splitlines()) - {unit})


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (OSError, ValueError, KeyError, psycopg.Error, subprocess.SubprocessError) as error:
        sys.exit(str(error))
