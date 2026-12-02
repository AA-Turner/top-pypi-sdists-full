from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.decide_ads_grow_suggestion_body import DecideAdsGrowSuggestionBody
from ...models.decide_ads_grow_suggestion_response_200 import DecideAdsGrowSuggestionResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    suggestion_id: UUID,
    *,
    body: DecideAdsGrowSuggestionBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/grow/{suggestion_id}/decide".format(
            connection_id=quote(str(connection_id), safe=""),
            suggestion_id=quote(str(suggestion_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DecideAdsGrowSuggestionResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DecideAdsGrowSuggestionResponse200.from_dict(response.json())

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
) -> Response[DecideAdsGrowSuggestionResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    suggestion_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideAdsGrowSuggestionBody,
) -> Response[DecideAdsGrowSuggestionResponse200 | Error]:
    """Mark a suggestion done or dismissed, or open again (za-85).

     Gated on `ads.manage`; audit action `ads.grow_decide`. `decision` is `done`, `dismissed` or `open`
    (`422 suggestionBadDecision` otherwise). A note for the people on the account: it changes nothing in
    the ad account.

    Args:
        connection_id (UUID):
        suggestion_id (UUID):
        body (DecideAdsGrowSuggestionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DecideAdsGrowSuggestionResponse200 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        suggestion_id=suggestion_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    suggestion_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideAdsGrowSuggestionBody,
) -> DecideAdsGrowSuggestionResponse200 | Error | None:
    """Mark a suggestion done or dismissed, or open again (za-85).

     Gated on `ads.manage`; audit action `ads.grow_decide`. `decision` is `done`, `dismissed` or `open`
    (`422 suggestionBadDecision` otherwise). A note for the people on the account: it changes nothing in
    the ad account.

    Args:
        connection_id (UUID):
        suggestion_id (UUID):
        body (DecideAdsGrowSuggestionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DecideAdsGrowSuggestionResponse200 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        suggestion_id=suggestion_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    suggestion_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideAdsGrowSuggestionBody,
) -> Response[DecideAdsGrowSuggestionResponse200 | Error]:
    """Mark a suggestion done or dismissed, or open again (za-85).

     Gated on `ads.manage`; audit action `ads.grow_decide`. `decision` is `done`, `dismissed` or `open`
    (`422 suggestionBadDecision` otherwise). A note for the people on the account: it changes nothing in
    the ad account.

    Args:
        connection_id (UUID):
        suggestion_id (UUID):
        body (DecideAdsGrowSuggestionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DecideAdsGrowSuggestionResponse200 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        suggestion_id=suggestion_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    suggestion_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideAdsGrowSuggestionBody,
) -> DecideAdsGrowSuggestionResponse200 | Error | None:
    """Mark a suggestion done or dismissed, or open again (za-85).

     Gated on `ads.manage`; audit action `ads.grow_decide`. `decision` is `done`, `dismissed` or `open`
    (`422 suggestionBadDecision` otherwise). A note for the people on the account: it changes nothing in
    the ad account.

    Args:
        connection_id (UUID):
        suggestion_id (UUID):
        body (DecideAdsGrowSuggestionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DecideAdsGrowSuggestionResponse200 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            suggestion_id=suggestion_id,
            client=client,
            body=body,
        )
    ).parsed
