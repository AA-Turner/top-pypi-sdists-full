"""Reserve local admission for old feasible jobs without preempting execution."""

from cosmosforge.server.queue import capacity, limits
from cosmosforge.server.queue.admission import local

WAIT_SECONDS = 15 * 60


def reserved_job(db, policy, usage, owners, budgets, rollout_free, rollout_usage,
                 concurrency_check, capacity_ready, rollout_condition):
    eligible = [owner for owner, pools in limits.available_pools(
        policy, usage, owners, '', budgets) if False in pools]
    if not eligible:
        return None
    rollout_owners = [owner for owner in eligible if rollout_free > 0
                      and rollout_usage[owner] < limits.rollout_budget(policy, owner)]
    condition = f"""state='queued' AND owner=ANY(%s)
        AND NOT COALESCE((settings->>'k8s')::boolean, false)
        AND NOT cancel_requested AND {capacity_ready} AND {concurrency_check}
        AND (owner=ANY(%s) OR NOT ({rollout_condition}))
        AND submitted_at <= now() - %s * interval '1 second'"""
    params = (eligible, rollout_owners, WAIT_SECONDS)
    if not db.execute(f'SELECT 1 FROM cf_jobs WHERE {condition} LIMIT 1', params).fetchone():
        return None
    try:
        cpus, ram, _, disk = capacity.local_budget()
    except (OSError, ValueError, KeyError):
        return None
    # Exclude requests that cannot fit even after running tasks drain. The
    # normal resource gate still checks live headroom before the claim.
    return db.execute(f"""SELECT run_id,task_id,owner FROM cf_jobs WHERE {condition}
        AND {local.FITS} ORDER BY submitted_at,ordinal,run_id,task_id LIMIT 1""",
        (*params, cpus, ram, disk)).fetchone()
