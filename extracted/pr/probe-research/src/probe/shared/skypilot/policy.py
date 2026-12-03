"""The admin policy a SkyPilot API server loads (`admin_policy: probe.shared.skypilot.policy.ProbePolicy`).
Imports SkyPilot, so only that server imports it: the CLI never does (the front door leaves it out)."""

from __future__ import annotations

import sky

from .skypilot import TaskView, link_request, log_once

#: What SkyPilot's request id reads outside a request (`common_utils.get_current_request_id`).
_NO_REQUEST_ID = "dummy-request-id"


class ProbePolicy(sky.AdminPolicy):
    """Links `sky jobs launch` / `sky launch` / `sky exec` to a Probe run; never refuses or slows a launch
    past 2 s (SkyPilot refuses a launch whose policy raises, so nothing here may)."""

    @classmethod
    def validate_and_mutate(cls, user_request: sky.UserRequest) -> sky.MutatedUserRequest:
        try:
            task = user_request.task
            changes = link_request(read_request(user_request))
            if changes is not None:
                if changes.envs:
                    task.update_envs(changes.envs)
                if changes.secrets:
                    task.update_secrets(changes.secrets)
                if changes.setup is not None:
                    task.setup = changes.setup
        except Exception as exc:  # noqa: BLE001 -- fail open (A4)
            log_once(f"policy:{type(exc).__name__}", f"left the request unchanged: {exc}")
        return sky.MutatedUserRequest(
            task=user_request.task, skypilot_config=user_request.skypilot_config
        )


def read_request(user_request: sky.UserRequest) -> TaskView:
    task = user_request.task
    name = user_request.request_name
    user = user_request.user
    return TaskView(
        request_name=str(getattr(name, "value", name)),
        is_client_side=bool(user_request.at_client_side),
        envs=dict(task.envs),
        setup=task.setup,
        clouds=tuple(str(r.cloud).lower() if r.cloud is not None else None for r in task.resources)
        or (None,),
        task_name=task.name,
        user_name=getattr(user, "name", None),
        request_id=_request_id(),
    )


def _request_id() -> str | None:
    from sky.utils import common_utils

    found = common_utils.get_current_request_id()
    return None if not found or found == _NO_REQUEST_ID else found
