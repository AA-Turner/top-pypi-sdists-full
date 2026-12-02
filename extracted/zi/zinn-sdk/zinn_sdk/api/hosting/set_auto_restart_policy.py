from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.auto_restart_policy import AutoRestartPolicy
from ...models.auto_restart_policy_update import AutoRestartPolicyUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AutoRestartPolicyUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/service-health/policy",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AutoRestartPolicy | Error | None:
    if response.status_code == 200:
        response_200 = AutoRestartPolicy.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AutoRestartPolicy | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: AutoRestartPolicyUpdate,
) -> Response[AutoRestartPolicy | Error]:
    """Change the auto-restart budget.

     **Staff only** (`sites.restart`), audit-logged. A wider budget means a genuinely flapping service is
    restarted more times before anybody is told about it, so the change is recorded with the actor who
    made it.

    Args:
        body (AutoRestartPolicyUpdate): A change to the auto-restart budget.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AutoRestartPolicy | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: AutoRestartPolicyUpdate,
) -> AutoRestartPolicy | Error | None:
    """Change the auto-restart budget.

     **Staff only** (`sites.restart`), audit-logged. A wider budget means a genuinely flapping service is
    restarted more times before anybody is told about it, so the change is recorded with the actor who
    made it.

    Args:
        body (AutoRestartPolicyUpdate): A change to the auto-restart budget.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AutoRestartPolicy | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: AutoRestartPolicyUpdate,
) -> Response[AutoRestartPolicy | Error]:
    """Change the auto-restart budget.

     **Staff only** (`sites.restart`), audit-logged. A wider budget means a genuinely flapping service is
    restarted more times before anybody is told about it, so the change is recorded with the actor who
    made it.

    Args:
        body (AutoRestartPolicyUpdate): A change to the auto-restart budget.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AutoRestartPolicy | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: AutoRestartPolicyUpdate,
) -> AutoRestartPolicy | Error | None:
    """Change the auto-restart budget.

     **Staff only** (`sites.restart`), audit-logged. A wider budget means a genuinely flapping service is
    restarted more times before anybody is told about it, so the change is recorded with the actor who
    made it.

    Args:
        body (AutoRestartPolicyUpdate): A change to the auto-restart budget.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AutoRestartPolicy | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
