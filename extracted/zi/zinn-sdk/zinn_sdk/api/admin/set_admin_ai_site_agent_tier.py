from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_site_agent_tier import AiSiteAgentTier
from ...models.ai_site_agent_tier_write import AiSiteAgentTierWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AiSiteAgentTierWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/ai/site-agent/tiers",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiSiteAgentTier | Error | None:
    if response.status_code == 200:
        response_200 = AiSiteAgentTier.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AiSiteAgentTier.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiSiteAgentTier | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiSiteAgentTierWrite,
) -> Response[AiSiteAgentTier | Error]:
    """Add or change an allowance tier.

     Keyed on `min_sites`, which is the tier's identity — two tiers at one threshold is an ambiguity
    rather than a configuration, and the database refuses it. Audit-logged.

    Args:
        body (AiSiteAgentTierWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentTier | Error]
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
    body: AiSiteAgentTierWrite,
) -> AiSiteAgentTier | Error | None:
    """Add or change an allowance tier.

     Keyed on `min_sites`, which is the tier's identity — two tiers at one threshold is an ambiguity
    rather than a configuration, and the database refuses it. Audit-logged.

    Args:
        body (AiSiteAgentTierWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentTier | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiSiteAgentTierWrite,
) -> Response[AiSiteAgentTier | Error]:
    """Add or change an allowance tier.

     Keyed on `min_sites`, which is the tier's identity — two tiers at one threshold is an ambiguity
    rather than a configuration, and the database refuses it. Audit-logged.

    Args:
        body (AiSiteAgentTierWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentTier | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AiSiteAgentTierWrite,
) -> AiSiteAgentTier | Error | None:
    """Add or change an allowance tier.

     Keyed on `min_sites`, which is the tier's identity — two tiers at one threshold is an ambiguity
    rather than a configuration, and the database refuses it. Audit-logged.

    Args:
        body (AiSiteAgentTierWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentTier | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
