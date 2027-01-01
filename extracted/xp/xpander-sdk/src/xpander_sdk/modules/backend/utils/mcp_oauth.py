import asyncio
from datetime import datetime, timezone
from typing import Callable, Optional
from loguru import logger
from xpander_sdk.consts.api_routes import APIRoute
from xpander_sdk.core.xpander_api_client import APIClient
from xpander_sdk.models.events import TaskUpdateEventType
from xpander_sdk.modules.agents.sub_modules.agent import Agent
from xpander_sdk.modules.tasks.sub_modules.task import Task, TaskUpdateEvent
from xpander_sdk.modules.tools_repository.models.mcp import (
    MCPOAuthGetTokenGenericResponse,
    MCPOAuthGetTokenResponse,
    MCPOAuthResponseType,
    MCPServerDetails,
)
from xpander_sdk.modules.backend.events_registry import EventsRegistry

POLLING_INTERVAL = 1  # every 1s
MAX_WAIT_FOR_LOGIN = 600  # 10 mintutes


async def push_event(
    task: Task,
    event: TaskUpdateEvent,
    event_type: TaskUpdateEventType,
    auth_events_callback: Optional[Callable] = None,
):
    client = APIClient(configuration=task.configuration)

    evt = TaskUpdateEvent(
        task_id=task.id,
        organization_id=task.organization_id,
        time=datetime.now(timezone.utc).isoformat(),
        type=event_type,
        data=event,
    )

    await client.make_request(
        path=APIRoute.PushExecutionEventToQueue.format(task_id=task.id),
        method="POST",
        payload=[evt.model_dump_safe()],
    )

    # AG-UI task data must never reach process-wide authentication callbacks.
    if evt.type in (TaskUpdateEventType.AguiStateSnapshot, TaskUpdateEventType.AguiStateDelta, TaskUpdateEventType.AguiRunError):
        return

    # Invoke both explicit callback and registered handlers
    # 1. Call explicit callback if provided
    if auth_events_callback:
        if asyncio.iscoroutinefunction(auth_events_callback):
            await auth_events_callback(task.configuration.state.agent, task, evt)
        else:
            auth_events_callback(task.configuration.state.agent, task, evt)

    # 2. Always invoke registered handlers from EventsRegistry
    registry = EventsRegistry()
    if registry.has_auth_handlers():
        await registry.invoke_auth_handlers(task.configuration.state.agent, task, evt)


def _run_fetch_headers(task: Task) -> Optional[dict]:
    """The run's own fetch credential, which proves to the controller that this worker holds the run it names on a token request."""
    from xpander_sdk.modules.backend.utils.run_fetch import run_fetch_key

    key = run_fetch_key(task)
    return {"x-xpander-sso-fetch": key} if key else None


EXT_MARK = "${ext:"


def holds_ext_ref(mcp_server: MCPServerDetails) -> bool:
    """Whether the server's key or a header names the external vault, which the controller reads for each run's own person."""
    values = [mcp_server.api_key, *(mcp_server.headers or {}).values()]
    return any(isinstance(v, str) and EXT_MARK in v for v in values)


async def get_ext_credentials(mcp_server: MCPServerDetails, task: Task) -> dict:
    """This run's own values for the server's external-vault key and headers, or the controller's statement of why not."""
    headers = _run_fetch_headers(task)
    user_id = task.input.user.id if task.input and task.input.user and task.input.user.id else "background"
    client = APIClient(configuration=task.configuration)
    answer = await client.make_request(
        path=APIRoute.GetMCPExtCredentials.format(agent_id=task.agent_id, user_id=user_id),
        method="POST",
        query={"execution_id": task.id},
        payload={"id": mcp_server.id, "url": mcp_server.url, "name": mcp_server.name},
        headers=headers,
    )
    return answer if isinstance(answer, dict) else {}


async def get_token(
    mcp_server: MCPServerDetails,
    task: Task,
    user_id: str,
    return_result: Optional[bool] = False,
    generate_login_url: Optional[bool] = True,
    force_refresh: Optional[bool] = False,
) -> MCPOAuthGetTokenResponse:
    client = APIClient(configuration=task.configuration)
    result: MCPOAuthGetTokenResponse = await client.make_request(
        path=APIRoute.GetUserMCPAuthToken.format(
            agent_id=task.agent_id, user_id=user_id
        ),
        method="POST",
        query={
            # every token is issued against the run it is for, so the controller can check the run's user
            **({"execution_id": task.id} if getattr(task, "id", None) else {}),
            "generate_login_url": generate_login_url,
            "is_app": task.is_app,
            "force_refresh": force_refresh,
        },
        payload=mcp_server.model_dump(),
        headers=_run_fetch_headers(task),
        model=MCPOAuthGetTokenResponse,
    )
    if result.type == MCPOAuthResponseType.TOKEN_READY or return_result:
        return result

    return None


async def authenticate_mcp_server(
    mcp_server: MCPServerDetails,
    task: Task,
    user_id: str,
    auth_events_callback: Optional[Callable] = None,
    force_refresh: Optional[bool] = False,
    wait_for_login: float = MAX_WAIT_FOR_LOGIN,
) -> MCPOAuthGetTokenResponse:
    """A token for the server, or the person's sign-in prompt pushed to the chat.

    wait_for_login is how long to poll for the person to finish signing in. 0 never waits: the card goes up and the
    LOGIN_REQUIRED result comes back at once, so a run is never held by a sign-in."""
    try:
        logger.info(f"Authenticating MCP Server {mcp_server.url}")

        user_identifier = (
            user_id
            if mcp_server.share_user_token_across_other_agents
            else f"{task.agent_id}_{user_id}"
        )

        result: MCPOAuthGetTokenResponse = await get_token(
            mcp_server=mcp_server,
            task=task,
            user_id=user_identifier,
            return_result=True,
            force_refresh=force_refresh,
        )

        if not result:
            raise Exception("Invalid response")

        if result.type == MCPOAuthResponseType.LOGIN_REQUIRED:
            logger.info(f"Initiating login for MCP Server {mcp_server.url}")
            # Notify user about login requirement
            await push_event(
                task=task,
                event=result,
                event_type=TaskUpdateEventType.AuthEvent,
                auth_events_callback=auth_events_callback,
            )
            if wait_for_login <= 0:
                return result

            # Poll for token with timeout
            elapsed_time = 0
            while elapsed_time < wait_for_login:
                await asyncio.sleep(POLLING_INTERVAL)
                elapsed_time += POLLING_INTERVAL

                # Check for token
                token_result = await get_token(
                    mcp_server=mcp_server,
                    task=task,
                    user_id=user_identifier,
                    generate_login_url=False,
                )
                if (
                    token_result
                    and token_result.type == MCPOAuthResponseType.TOKEN_READY
                ):
                    logger.info(f"Successful login for MCP Server {mcp_server.url}")
                    redacted_token_result = MCPOAuthGetTokenResponse(
                        **token_result.model_dump_safe()
                    )
                    redacted_token_result.data.access_token = "REDACTED"
                    redacted_token_result.data.server_url = mcp_server.url
                    redacted_token_result.data.server_name = (
                        mcp_server.name or mcp_server.url
                    )
                    await push_event(
                        task=task,
                        event=redacted_token_result,
                        event_type=TaskUpdateEventType.AuthEvent,
                        auth_events_callback=auth_events_callback,
                    )
                    return token_result

            # Timeout reached
            raise TimeoutError(
                f"Authentication timeout for MCP Server {mcp_server.url} after {wait_for_login} seconds"
            )

        if result.type == MCPOAuthResponseType.TOKEN_READY:
            logger.info(f"Token ready for MCP Server {mcp_server.url}")
            redacted_token_result = MCPOAuthGetTokenResponse(**result.model_dump_safe())
            redacted_token_result.data.access_token = "REDACTED"
            redacted_token_result.data.server_url = mcp_server.url
            redacted_token_result.data.server_name = mcp_server.name or mcp_server.url
            await push_event(
                task=task,
                event=redacted_token_result,
                event_type=TaskUpdateEventType.AuthEvent,
                auth_events_callback=auth_events_callback,
            )

        return result
    except Exception as e:
        error = f"Failed to process MCP Auth - {str(e)}"
        logger.error(error)
        return MCPOAuthGetTokenResponse(
            type=MCPOAuthResponseType.TOKEN_ISSUE,
            data=MCPOAuthGetTokenGenericResponse(
                message=error,
                server_url=mcp_server.url,
                server_name=mcp_server.name or mcp_server.url,
            ),
        )
