"""The SkyPilot API server plugin (`~/.sky/plugins.yaml`: `class: probe.shared.skypilot.plugin.ProbePlugin`): records
each managed job id and task -> that task's run once SkyPilot has given the id out (A16, D1), which the policy cannot
see. Imports SkyPilot, so only that server imports it."""

from __future__ import annotations

from sky.server import plugin_hooks, plugins

from .chain import ChainedPolicy, clear_team_policy, note_team_policy
from .outcome import ChainState, save_chain_state
from .policy import ProbePolicy, apply_link
from .skypilot import RUN_ID_ENV, STATUS_BUDGET_SECONDS, TOKEN_SECRET, log, log_once, record_jobs, run_within

HOOK_ID = "probe.record_managed_jobs"
#: Set on SkyPilot's loader once wrapped: a plugin installed twice in one process (MAIN, then UVICORN) wraps once.
WRAPPED_MARK = "__probe_chain__"
#: `plugins.PluginContext.CONTROLLER.value`: the jobs/serve controller process.
CONTROLLER_CONTEXT = "controller"


class ProbePlugin(plugins.BasePlugin):
    @property
    def name(self) -> str:
        return "probe"

    def install(self, extension_context) -> None:
        plugin_hooks.register_managed_job_submitted_hook(HOOK_ID, record_submitted)
        # A jobs or serve controller drops `admin_policy` so a recovery never runs a policy again
        # (`sky/utils/controller_utils.py:609-612`): a wrapper there would turn "no policy" into Probe's link.
        if getattr(getattr(extension_context, "context", None), "value", None) != CONTROLLER_CONTEXT:
            install_policy_chain()


def install_policy_chain() -> bool:
    """D1: wrap SkyPilot's policy loader (`admin_policy_utils._get_policy_impl`, read on every apply) so whatever
    `admin_policy` names runs first, then Probe's link. Probe's own `ProbePolicy` is left as it is (it chains
    itself, D2). False, logged and put in the status file (D6), when this SkyPilot has no such loader."""
    try:
        from sky.utils import admin_policy_utils

        original = admin_policy_utils._get_policy_impl
    except (ImportError, AttributeError) as exc:
        log_once("chain:unavailable", f"can't chain the team's admin policy ({exc}): Probe links launches only "
                 "while admin_policy is probe.shared.skypilot.policy.ProbePolicy")  # fmt: skip
        note_wrapper(ChainState.UNAVAILABLE)
        return False
    if not getattr(original, WRAPPED_MARK, False):

        def load_policy(location):
            policy = original(location)
            if isinstance(policy, ProbePolicy):
                clear_team_policy()
                return policy
            note_team_policy(location)
            return ChainedPolicy(policy, apply_link)

        setattr(load_policy, WRAPPED_MARK, True)
        load_policy.__wrapped__ = original
        admin_policy_utils._get_policy_impl = load_policy
        log.info("probe: admin policy chain on: the server's admin_policy runs first, then Probe's link")
        note_wrapper(ChainState.ACTIVE)
    return True


def note_wrapper(state: ChainState) -> None:
    """The wrapper's state in the status file: bounded, never raises (D6)."""
    run_within(STATUS_BUDGET_SECONDS, lambda: save_chain_state(state), what="policy status file")


def record_submitted(job_ids, dag, blob_id, user_hash) -> None:
    """SkyPilot's `managed_job_submitted` hook: best-effort, 2 s at most, never raises. A task's index in `dag.tasks`
    is SkyPilot's `task_id` for it. Each task's run token (its `PROBE_TOKEN` secret, else env) goes along: it
    records a run this server's key may not (`probe exec -- sky jobs launch`)."""
    del blob_id, user_hash
    try:
        record_jobs(
            job_ids,
            [task.envs.get(RUN_ID_ENV, "") for task in dag.tasks],
            task_tokens=[
                read_secret(task, TOKEN_SECRET) or task.envs.get(TOKEN_SECRET, "") for task in dag.tasks
            ],
        )
    except Exception as exc:  # noqa: BLE001 -- a hook must not touch the launch
        log_once(f"plugin:{type(exc).__name__}", f"did not record the job ids: {exc}")


def read_secret(task, name: str) -> str:
    """A task's secret in plain text ("" for none): SkyPilot keeps them as pydantic `SecretStr`, an older or
    hand-built task as plain strings."""
    value = (getattr(task, "secrets", None) or {}).get(name)
    reveal = getattr(value, "get_secret_value", None)
    value = reveal() if callable(reveal) else value
    return value if isinstance(value, str) else ""
