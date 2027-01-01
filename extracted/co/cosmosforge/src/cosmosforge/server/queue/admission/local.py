"""Reserve declared Docker resources before claiming a task, under the queue lock."""

from cosmosforge.server.queue import capacity

DEFAULTS = (2, 4096, 4096)
FIELDS = tuple(f"COALESCE((settings->'local_resources'->>{i})::float, {default})"
               for i, default in enumerate(DEFAULTS))
FITS = " AND ".join(f"{field} <= %s" for field in FIELDS)


def remaining(db, host):
    try:
        cpus, ram, available, disk = capacity.local_budget()
    except (OSError, ValueError, KeyError):
        return None
    used = db.execute(f"""SELECT {', '.join(f'COALESCE(sum({field}), 0) AS r{i}' for i, field in enumerate(FIELDS))}
        FROM cf_jobs WHERE state='running'
        AND NOT COALESCE((settings->>'k8s')::boolean, false) AND worker_host=%s""",
        (host,)).fetchone()
    # Reserve against available memory too: newly claimed tasks may not have
    # allocated their declared memory yet, and unrelated processes share the host.
    return (max(0, cpus - used['r0']), max(0, min(available, ram) - used['r1']),
            max(0, disk - used['r2']))
