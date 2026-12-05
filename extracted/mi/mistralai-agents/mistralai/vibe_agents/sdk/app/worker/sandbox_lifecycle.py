"""Optional worker-owned durability, independent of provider and Session lifetime."""

from collections.abc import Callable

from pydantic import JsonValue

from mistralai.vibe.harness.runtime.sandbox import (
    SandboxCheckpoints,
    SandboxDurability,
)
from mistralai.vibe_agents import session_workflow as wire

# Called with the start input, the attested caller (None for a Session that runs for no user), the
# lifecycle state carried across Continue-As-New, and the chain id: the id of the chain's first run, the
# same in every run of the chain and when a run replays or is reset, and new for each revival. Not the
# Workflow id, which is the Session id in every chain of the Session.
type SandboxLifecycleFactory = Callable[
    [wire.SessionWorkflowStartInput, wire.Principal | None, dict[str, JsonValue] | None, str],
    SandboxDurability | None,
]


def checkpoints_factory(
    params: wire.SessionWorkflowStartInput,
    principal: wire.Principal | None,
    state: dict[str, JsonValue] | None,
    chain_id: str,
) -> SandboxCheckpoints:
    """The ``SandboxLifecycleFactory`` of a worker whose agent runs on a sandbox that checkpoints, as a
    ``BlokhusSandbox`` does."""

    del principal, chain_id
    return SandboxCheckpoints.from_continuation(state, session_id=str(params.session_id))
