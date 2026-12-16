"""The admin policy a SkyPilot API server loads (`admin_policy: probe.shared.skypilot.policy.ProbePolicy`).
Imports SkyPilot, so only that server imports it: the CLI never does (the front door leaves it out)."""

from __future__ import annotations

import sky

from .chain import run_chain
from .request_state import REQUEST_STATES, RequestState
from .skypilot import LINKED_REQUESTS, TaskView, link_request, log_once

#: What SkyPilot's request id reads outside a request (`common_utils.get_current_request_id`).
_NO_REQUEST_ID = "dummy-request-id"


class ProbePolicy(sky.AdminPolicy):
    """Links each task of `sky jobs launch` / `sky launch` / `sky exec` / `sky serve up|update` to a Probe run; never
    refuses or slows a launch past 2 s (SkyPilot refuses a launch whose policy raises, so nothing here may). It reads
    no team policy from the request: the request's config carries each user's own overrides (`plugins` included),
    so a user could skip, swap or exfiltrate it. A team's policy runs first only as the server's `admin_policy` (D1)."""

    @classmethod
    def validate_and_mutate(cls, user_request: sky.UserRequest) -> sky.MutatedUserRequest:
        return run_chain(None, user_request, apply_link)


def apply_link(user_request: sky.UserRequest, marker) -> None:
    """Probe's link on `user_request`'s task, in place. Fails open (A4): it never raises."""
    try:
        task = user_request.task
        view, request = read_request(user_request, marker)
        changes = link_request(view, request=request)
        if changes is not None:
            if changes.envs:
                task.update_envs(changes.envs)
            if changes.secrets:
                task.update_secrets(changes.secrets)
            if changes.setup is not None:
                task.setup = changes.setup
            if changes.run is not None:
                task.run = changes.run
    except Exception as exc:  # noqa: BLE001 -- fail open (A4)
        log_once(f"policy:{type(exc).__name__}", f"left the request unchanged: {exc}")


def read_request(user_request: sky.UserRequest, marker=None) -> tuple[TaskView, RequestState | None]:
    """The task as the link reads it, and its request's state. SkyPilot passes no task index: the position comes
    from `REQUEST_STATES`, keyed by request id and this pass's config object (`marker`, default the request's own;
    `request_state.py`, D1)."""
    task = user_request.task
    name = str(getattr(user_request.request_name, "value", user_request.request_name))
    is_client_side = bool(user_request.at_client_side)
    request_id = _request_id()
    position, request = 0, None
    if not is_client_side and name in LINKED_REQUESTS:
        position, request = REQUEST_STATES.take_position(
            request_id, user_request.skypilot_config if marker is None else marker
        )
    view = TaskView(
        request_name=name,
        is_client_side=is_client_side,
        envs=dict(task.envs),
        setup=task.setup,
        run=task.run if isinstance(task.run, str) else None,
        clouds=tuple(str(r.cloud).lower() if r.cloud is not None else None for r in task.resources)
        or (None,),
        is_spot=bool(task.resources) and all(getattr(r, "use_spot", False) for r in task.resources),
        task_name=task.name,
        user_name=getattr(user_request.user, "name", None),
        request_id=request_id,
        position=position,
        is_pool=bool(getattr(getattr(task, "service", None), "pool", False)),
        cluster_name=getattr(getattr(user_request, "request_options", None), "cluster_name", None),
        is_serve_consolidated=_is_serve_consolidated(user_request.skypilot_config),
    )
    return view, request


def _is_serve_consolidated(config) -> bool:
    """`serve.controller.consolidation_mode` of the server's config: its replicas launch through this server."""
    serve = config.get("serve") if isinstance(config, dict) else None
    controller = serve.get("controller") if isinstance(serve, dict) else None
    return bool(controller.get("consolidation_mode")) if isinstance(controller, dict) else False


def _request_id() -> str | None:
    from sky.utils import common_utils

    found = common_utils.get_current_request_id()
    return None if not found or found == _NO_REQUEST_ID else found
