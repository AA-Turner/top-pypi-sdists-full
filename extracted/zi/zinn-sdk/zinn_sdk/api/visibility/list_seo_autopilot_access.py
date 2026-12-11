from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_seo_autopilot_access_response_200 import ListSeoAutopilotAccessResponse200
from ...types import Response


def _get_kwargs(
    brand_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/brands/{brand_id}/access".format(
            brand_id=quote(str(brand_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSeoAutopilotAccessResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSeoAutopilotAccessResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListSeoAutopilotAccessResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListSeoAutopilotAccessResponse200]:
    """Platforms the customer can hand to our team, with the address to add.

     Done-for-you invite flows. One row per platform the customer can grant our team access to: Google
    Business Profile and YouTube (manager), Apple Business Connect (team member), Meta (partner, by our
    Business portfolio ID) and LinkedIn (page admin). Google, YouTube and Apple invite the brand's own
    listings mailbox; Meta and LinkedIn are listed only when our identity is configured. `state`:
    `not_started`, `waiting_on_you`, `checking` (the customer pressed Done; our team accepts it),
    `active`, `stopped`. No charge. `404` for another organisation's business.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSeoAutopilotAccessResponse200]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListSeoAutopilotAccessResponse200 | None:
    """Platforms the customer can hand to our team, with the address to add.

     Done-for-you invite flows. One row per platform the customer can grant our team access to: Google
    Business Profile and YouTube (manager), Apple Business Connect (team member), Meta (partner, by our
    Business portfolio ID) and LinkedIn (page admin). Google, YouTube and Apple invite the brand's own
    listings mailbox; Meta and LinkedIn are listed only when our identity is configured. `state`:
    `not_started`, `waiting_on_you`, `checking` (the customer pressed Done; our team accepts it),
    `active`, `stopped`. No charge. `404` for another organisation's business.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSeoAutopilotAccessResponse200
    """

    return sync_detailed(
        brand_id=brand_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListSeoAutopilotAccessResponse200]:
    """Platforms the customer can hand to our team, with the address to add.

     Done-for-you invite flows. One row per platform the customer can grant our team access to: Google
    Business Profile and YouTube (manager), Apple Business Connect (team member), Meta (partner, by our
    Business portfolio ID) and LinkedIn (page admin). Google, YouTube and Apple invite the brand's own
    listings mailbox; Meta and LinkedIn are listed only when our identity is configured. `state`:
    `not_started`, `waiting_on_you`, `checking` (the customer pressed Done; our team accepts it),
    `active`, `stopped`. No charge. `404` for another organisation's business.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSeoAutopilotAccessResponse200]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListSeoAutopilotAccessResponse200 | None:
    """Platforms the customer can hand to our team, with the address to add.

     Done-for-you invite flows. One row per platform the customer can grant our team access to: Google
    Business Profile and YouTube (manager), Apple Business Connect (team member), Meta (partner, by our
    Business portfolio ID) and LinkedIn (page admin). Google, YouTube and Apple invite the brand's own
    listings mailbox; Meta and LinkedIn are listed only when our identity is configured. `state`:
    `not_started`, `waiting_on_you`, `checking` (the customer pressed Done; our team accepts it),
    `active`, `stopped`. No charge. `404` for another organisation's business.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSeoAutopilotAccessResponse200
    """

    return (
        await asyncio_detailed(
            brand_id=brand_id,
            client=client,
        )
    ).parsed
