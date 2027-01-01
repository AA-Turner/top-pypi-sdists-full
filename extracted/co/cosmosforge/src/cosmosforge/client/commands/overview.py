"""Render priority-user system summaries without fetching full reports."""

import json

import typer
from rich.console import Console
from rich.table import Table

from cosmosforge.client.config import load_config
from cosmosforge.client.formatting.timestamps import TIMEZONE_LABEL, format_timestamp


def display(*, output, limit, offset, owner, state, kind, target):
    from cosmosforge.client.cli import _client

    params = {"limit": limit, "offset": offset}
    params.update({key: value for key, value in
                   {"owner": owner, "state": state, "kind": kind, "target": target}.items() if value})
    with _client(load_config()) as client:
        response = client.get("/overview/summary", params=params)
    if response.status_code != 200:
        if response.status_code == 404:
            typer.echo("This server does not support the operational overview yet.", err=True)
            raise typer.Exit(1)
        typer.echo(f"Overview failed: {response.text}", err=True)
        raise typer.Exit(1)
    data = response.json()
    if output == "json":
        typer.echo(json.dumps(data, indent=2))
        return
    console = Console()
    local = data["local_resources"]
    cpu = "n/a" if local["cpu_percent"] is None else f"{local['cpu_percent']:.1f}%"
    disks = local.get('disks')
    disk_text = (' | '.join(f"{path} {_usage(disks.get(path))}" for path in ('/', '/data'))
                 if disks is not None else f"Disk {_usage(local.get('disk'))}")
    console.print(f"Local host: CPU {cpu} | RAM {_usage(local['memory'])} | {disk_text}", markup=False)
    _cluster(console, data.get('k8s_resources'))
    pools = Table("Backend", "Review\nrunning", "Review\npending", "Rollout\nrunning", "Rollout\npending",
                  "Task slots\nused / limit", "Free", box=None)
    for backend, row in data["backends"].items():
        slots = row["slots"]
        pools.add_row({"docker": "Local", "k8s": "K8s"}[backend],
                      *(str(row["runs"][kind][state]) for kind in ("review", "rollout")
                        for state in ("running", "pending")),
                      f"{slots['used']} / {slots['limit']}", str(slots["free"]))
    console.print(pools)
    users = Table("User", "Running runs", "Pending runs", "Completed (last hour)", box=None)
    for row in data["users"]:
        users.add_row(row["user"], str(row["running"]), str(row["pending"]),
                      str(row.get("completed_last_hour", "n/a")))
    if data["users"]:
        console.print(users, markup=False)
    else:
        console.print("No matching active or recently completed runs.")
    errors = data["recent_errors"]
    console.print(f"Runs with errors in the last hour: {errors['total']}")
    if errors["runs"]:
        runs = Table("Run ID", "User", "Type", "Backend", "Failed tasks", f"Latest error ({TIMEZONE_LABEL})", box=None)
        for row in errors["runs"]:
            runs.add_row(row["run_id"], row["user"], row["kind"],
                         ", ".join("Local" if name == "docker" else "K8s" for name in row["backends"]),
                         str(row["failed_tasks"]), format_timestamp(row.get("latest_error_at")))
        console.print(runs, markup=False)
    if errors["total"] > len(errors["runs"]):
        console.print(f"Showing {len(errors['runs'])} of {errors['total']} error runs; offset {offset}.")


def _usage(row):
    if row is None:
        return "n/a"
    return f"{row['used_percent']:.1f}% ({row['available_bytes'] / 1024**3:,.1f} GiB free)"


def _cluster(console, cluster):
    if not cluster:
        return
    nodes = cluster.get('nodes')
    if nodes:
        usage, capacity = nodes.get('usage'), nodes['capacity']
        cpu = (f"{usage['cpu_cores']:.1f} / {capacity['cpu_cores']:g} cores" if usage else
               f"n/a / {capacity['cpu_cores']:g} cores")
        memory = (f"{usage['memory_bytes']/1024**3:.1f} / {capacity['memory_bytes']/1024**3:.1f} GiB" if usage else
                  f"n/a / {capacity['memory_bytes']/1024**3:.1f} GiB")
        console.print(f"K8s nodes (whole cluster): {nodes['ready']}/{nodes['count']} ready | CPU {cpu} | RAM {memory}", markup=False)
        available = nodes['allocatable']
        console.print(f"  Allocatable: CPU {available['cpu_cores']:g} cores | RAM {available['memory_bytes']/1024**3:.1f} GiB | Pods {available['pods']:g}", markup=False)
    else:
        console.print("K8s physical resources: n/a (node capacity/metrics unavailable)", markup=False)
    namespace = cluster.get('namespace_usage')
    if namespace:
        measured = namespace.get('usage')
        coverage = f"{namespace['metrics_pods']}/{namespace['active_pods']} pods measured"
        sample = measured if measured is not None else namespace.get('sampled_usage')
        actual = (f"CPU {sample['cpu_cores']:.2f} cores | RAM {sample['memory_bytes']/1024**3:.2f} GiB"
                  if sample is not None else "CPU/RAM n/a")
        if measured is None:
            actual += f" ({'partial; ' if sample is not None else ''}{coverage})"
        console.print(f"K8s namespace {cluster.get('namespace', '')}: {namespace['running_pods']} running, {namespace['pending_pods']} pending pods | {actual}", markup=False)
    for quota in cluster.get('quotas', []):
        parts=[]
        for key, label, scale, unit in [('requests.cpu','CPU requests',1,' cores'),
                                      ('requests.memory','RAM requests',1024**3,' GiB'),
                                      ('pods','Pods',1,''),
                                      ('requests.ephemeral-storage','Storage requests',1024**3,' GiB')]:
            row=quota['resources'].get(key)
            if row: parts.append(f"{label} {row['used']/scale:g}/{row['hard']/scale:g}{unit}")
        console.print(f"K8s quota {quota['name']}: " + ' | '.join(parts), markup=False)
    if cluster.get('unavailable'):
        console.print('K8s unavailable: ' + ', '.join(f"{key}={reason}" for key,reason in cluster['unavailable'].items()), markup=False)
