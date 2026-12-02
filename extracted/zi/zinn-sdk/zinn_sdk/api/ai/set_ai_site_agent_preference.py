from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_site_agent_preference import AiSiteAgentPreference
from ...models.ai_site_agent_preference_write import AiSiteAgentPreferenceWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AiSiteAgentPreferenceWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ai/site-agent/preferences",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiSiteAgentPreference | Error | None:
    if response.status_code == 200:
        response_200 = AiSiteAgentPreference.from_dict(response.json())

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
) -> Response[AiSiteAgentPreference | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiSiteAgentPreferenceWrite,
) -> Response[AiSiteAgentPreference | Error]:
    """Choose what the AI may do for one kind of fix.

     Records the customer's wish. The **requested** value is stored, never the clamped one: a customer
    who asks for "just fix it" on a fix still earning its rung keeps that setting, and it takes effect
    on its own the day the fix is promoted. Storing the clamp instead would quietly downgrade them for
    ever with no way to see it had happened.

    An unknown action or remedy key is a `422` naming it, never a silently ignored write. Requires
    `sites.view`.

    Args:
        body (AiSiteAgentPreferenceWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentPreference | Error]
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
    client: AuthenticatedClient | Client,
    body: AiSiteAgentPreferenceWrite,
) -> AiSiteAgentPreference | Error | None:
    """Choose what the AI may do for one kind of fix.

     Records the customer's wish. The **requested** value is stored, never the clamped one: a customer
    who asks for "just fix it" on a fix still earning its rung keeps that setting, and it takes effect
    on its own the day the fix is promoted. Storing the clamp instead would quietly downgrade them for
    ever with no way to see it had happened.

    An unknown action or remedy key is a `422` naming it, never a silently ignored write. Requires
    `sites.view`.

    Args:
        body (AiSiteAgentPreferenceWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentPreference | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiSiteAgentPreferenceWrite,
) -> Response[AiSiteAgentPreference | Error]:
    """Choose what the AI may do for one kind of fix.

     Records the customer's wish. The **requested** value is stored, never the clamped one: a customer
    who asks for "just fix it" on a fix still earning its rung keeps that setting, and it takes effect
    on its own the day the fix is promoted. Storing the clamp instead would quietly downgrade them for
    ever with no way to see it had happened.

    An unknown action or remedy key is a `422` naming it, never a silently ignored write. Requires
    `sites.view`.

    Args:
        body (AiSiteAgentPreferenceWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentPreference | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AiSiteAgentPreferenceWrite,
) -> AiSiteAgentPreference | Error | None:
    """Choose what the AI may do for one kind of fix.

     Records the customer's wish. The **requested** value is stored, never the clamped one: a customer
    who asks for "just fix it" on a fix still earning its rung keeps that setting, and it takes effect
    on its own the day the fix is promoted. Storing the clamp instead would quietly downgrade them for
    ever with no way to see it had happened.

    An unknown action or remedy key is a `422` naming it, never a silently ignored write. Requires
    `sites.view`.

    Args:
        body (AiSiteAgentPreferenceWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentPreference | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
