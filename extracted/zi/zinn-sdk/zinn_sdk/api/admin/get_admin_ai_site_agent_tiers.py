from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_site_agent_tier_list import AiSiteAgentTierList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ai/site-agent/tiers",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiSiteAgentTierList | Error | None:
    if response.status_code == 200:
        response_200 = AiSiteAgentTierList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiSiteAgentTierList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiSiteAgentTierList | Error]:
    """The self-serve check allowance tiers.

     The tier applied to an organization is the one with the **highest** `min_sites` that is less than or
    equal to its site count, so tiers compose without upper bounds anyone has to keep in sync with the
    next row.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentTierList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AiSiteAgentTierList | Error | None:
    """The self-serve check allowance tiers.

     The tier applied to an organization is the one with the **highest** `min_sites` that is less than or
    equal to its site count, so tiers compose without upper bounds anyone has to keep in sync with the
    next row.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentTierList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiSiteAgentTierList | Error]:
    """The self-serve check allowance tiers.

     The tier applied to an organization is the one with the **highest** `min_sites` that is less than or
    equal to its site count, so tiers compose without upper bounds anyone has to keep in sync with the
    next row.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentTierList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AiSiteAgentTierList | Error | None:
    """The self-serve check allowance tiers.

     The tier applied to an organization is the one with the **highest** `min_sites` that is less than or
    equal to its site count, so tiers compose without upper bounds anyone has to keep in sync with the
    next row.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentTierList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
