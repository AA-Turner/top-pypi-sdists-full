from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_prospecting_info_envelope import AdsProspectingInfoEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/prospecting".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsProspectingInfoEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdsProspectingInfoEnvelope.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsProspectingInfoEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsProspectingInfoEnvelope | Error]:
    """The Prospecting template's choices - business types, starter negatives, budget (za-158).

     Gated on `ads.view`. On the caller's own connection. The intents (category, problem, paid-competitor
    alternative, brand), the match types every keyword starts on (EXACT and PHRASE), each business type
    with its starter negatives and whether it is paid by default, the Recommended daily budget (five
    whole units of the account currency, also the floor) and how many prospecting templates wait for
    approval (docs/1006 §93). Read from stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProspectingInfoEnvelope | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsProspectingInfoEnvelope | Error | None:
    """The Prospecting template's choices - business types, starter negatives, budget (za-158).

     Gated on `ads.view`. On the caller's own connection. The intents (category, problem, paid-competitor
    alternative, brand), the match types every keyword starts on (EXACT and PHRASE), each business type
    with its starter negatives and whether it is paid by default, the Recommended daily budget (five
    whole units of the account currency, also the floor) and how many prospecting templates wait for
    approval (docs/1006 §93). Read from stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProspectingInfoEnvelope | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsProspectingInfoEnvelope | Error]:
    """The Prospecting template's choices - business types, starter negatives, budget (za-158).

     Gated on `ads.view`. On the caller's own connection. The intents (category, problem, paid-competitor
    alternative, brand), the match types every keyword starts on (EXACT and PHRASE), each business type
    with its starter negatives and whether it is paid by default, the Recommended daily budget (five
    whole units of the account currency, also the floor) and how many prospecting templates wait for
    approval (docs/1006 §93). Read from stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProspectingInfoEnvelope | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsProspectingInfoEnvelope | Error | None:
    """The Prospecting template's choices - business types, starter negatives, budget (za-158).

     Gated on `ads.view`. On the caller's own connection. The intents (category, problem, paid-competitor
    alternative, brand), the match types every keyword starts on (EXACT and PHRASE), each business type
    with its starter negatives and whether it is paid by default, the Recommended daily budget (five
    whole units of the account currency, also the floor) and how many prospecting templates wait for
    approval (docs/1006 §93). Read from stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProspectingInfoEnvelope | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
