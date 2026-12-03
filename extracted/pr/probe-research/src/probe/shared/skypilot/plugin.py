"""The SkyPilot API server plugin (`~/.sky/plugins.yaml`: `class: probe.shared.skypilot.plugin.ProbePlugin`): records
each managed job id -> its run once SkyPilot has given the id out (A16), which the policy cannot see. Imports
SkyPilot, so only that server imports it."""

from __future__ import annotations

from sky.server import plugin_hooks, plugins

from .skypilot import RUN_ID_ENV, log_once, record_jobs

HOOK_ID = "probe.record_managed_jobs"


class ProbePlugin(plugins.BasePlugin):
    @property
    def name(self) -> str:
        return "probe"

    def install(self, extension_context) -> None:
        plugin_hooks.register_managed_job_submitted_hook(HOOK_ID, record_submitted)


def record_submitted(job_ids, dag, blob_id, user_hash) -> None:
    """SkyPilot's `managed_job_submitted` hook: best-effort, 2 s at most, never raises."""
    del blob_id, user_hash
    try:
        record_jobs(job_ids, [task.envs.get(RUN_ID_ENV, "") for task in dag.tasks])
    except Exception as exc:  # noqa: BLE001 -- a hook must not touch the launch
        log_once(f"plugin:{type(exc).__name__}", f"did not record the job ids: {exc}")
