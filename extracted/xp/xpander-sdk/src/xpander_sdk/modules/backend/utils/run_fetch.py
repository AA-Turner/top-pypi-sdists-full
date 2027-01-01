"""The fetch credential of a run posted straight to this container's /invoke.

A worker gets its run's fetch credential (`payload_extension["sso_fetch_key"]`) stamped on the delivery the
controller hands it. A run posted to a container agent's /invoke comes from its caller instead, so the pod asks
the controller for it once, showing the pod key the controller put in the pod's env, and keeps it on a private task
attribute: the task the /invoke caller gets back (events, the final dump) never carries it. The SDK sends it on
every token request of the run (`run_fetch_key`).
"""

import asyncio
import os
from typing import Any, Optional

from loguru import logger

RUN_FETCH_FIELD = "sso_fetch_key"
AGENT_POD_KEY_ENV = "XPANDER_AGENT_POD_KEY"
AGENT_POD_KEY_HEADER = "x-xpander-agent-pod-key"
# a hung controller costs a run this much before it starts without the credential
RUN_FETCH_TIMEOUT_SECONDS = 5.0


def _without_fetch_key(extension: Any) -> Any:
    if isinstance(extension, dict) and RUN_FETCH_FIELD in extension:
        return {k: v for k, v in extension.items() if k != RUN_FETCH_FIELD}
    return extension


async def take_run_fetch_key(task: Any, configuration: Any, agent_id: str) -> Optional[str]:
    """The run's fetch credential, taken from the controller and stamped on the task; None when the controller gives none."""
    # a credential only ever comes from the controller: one in the posted body is dropped
    task.payload_extension = _without_fetch_key(getattr(task, "payload_extension", None))
    if str(getattr(task, "agent_id", "") or "") != str(agent_id):
        # only this container's own agent's runs: another agent's credential is never asked for
        logger.warning(f"event=sdk.run_fetch.skipped task_id={task.id} reason=agent_mismatch")
        return None
    key = await _ask_run_fetch_key(task, configuration, agent_id)
    if not key:
        return None
    try:
        task._run_fetch_key = key
    except (AttributeError, ValueError):
        logger.warning(f"event=sdk.run_fetch.not_kept task_id={task.id}")
        return None
    return key


def run_fetch_key(task: Any) -> Optional[str]:
    """The run's fetch credential: stamped on a worker's delivery, or taken by this container for an /invoke run."""
    extension = getattr(task, "payload_extension", None)
    key = extension.get(RUN_FETCH_FIELD) if isinstance(extension, dict) else None
    if not key:
        key = getattr(task, "_run_fetch_key", None)
    return key if isinstance(key, str) and key else None


async def _ask_run_fetch_key(task: Any, configuration: Any, agent_id: str) -> Optional[str]:
    import httpx

    from xpander_sdk.consts.api_routes import APIRoute
    from xpander_sdk.core.xpander_api_client import APIClient

    pod_key = os.getenv(AGENT_POD_KEY_ENV, "").strip()
    if not pod_key:
        # a pod started before the controller issued pod keys: the controller would refuse, so it is not asked
        logger.info(f"event=sdk.run_fetch.skipped task_id={task.id} reason=no_pod_key")
        return None
    try:
        answer = await asyncio.wait_for(
            APIClient(configuration=configuration).make_request(
                path=APIRoute.TakeRunFetchKey.value.format(agent_id=agent_id, task_id=task.id),
                method="POST",
                headers={AGENT_POD_KEY_HEADER: pod_key},
            ),
            timeout=RUN_FETCH_TIMEOUT_SECONDS,
        )
    except httpx.HTTPStatusError as e:
        # 404 on a controller from before the route: the run goes on, and the controller decides what it may read
        logger.warning(f"event=sdk.run_fetch.unread task_id={task.id} status={e.response.status_code}")
        return None
    except Exception as e:
        logger.warning(f"event=sdk.run_fetch.unread task_id={task.id} error={type(e).__name__}")
        return None
    key = answer.get(RUN_FETCH_FIELD) if isinstance(answer, dict) else None
    return key if isinstance(key, str) and key else None
