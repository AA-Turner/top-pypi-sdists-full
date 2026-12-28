from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_search_progress import DomainSearchProgress
from ...models.error import Error
from ...models.public_domain_search_request import PublicDomainSearchRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/domains/searches",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainSearchProgress | Error | None:
    if response.status_code == 202:
        response_202 = DomainSearchProgress.from_dict(response.json())

        return response_202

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
) -> Response[DomainSearchProgress | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> Response[DomainSearchProgress | Error]:
    """Start an asynchronous domain availability search.

     Starts an **asynchronous** availability search and answers `202` at once. The body is the same as
    `searchPublicDomains` and so are the validation, the fan-out cap, the selling rules and the rate
    limit (charged here, once). Every name the 60-second availability cache already knows is answered in
    `results`; every other name is in `pending` and is checked by the registrar in a durable background
    activity with its own timeout, so a slow registrar is waited for rather than reported as "could not
    check". Poll `GET /v1/public/domains/searches/{search_id}` every `poll_after_ms` until `complete` is
    true; rows appear as each batch of names is answered. A name is `reason: availability_unknown` only
    after its background check has spent its whole budget. Availability tokens and prices are minted on
    every response, never stored.

    Args:
        currency (str | Unset):
        body (PublicDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchProgress | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> DomainSearchProgress | Error | None:
    """Start an asynchronous domain availability search.

     Starts an **asynchronous** availability search and answers `202` at once. The body is the same as
    `searchPublicDomains` and so are the validation, the fan-out cap, the selling rules and the rate
    limit (charged here, once). Every name the 60-second availability cache already knows is answered in
    `results`; every other name is in `pending` and is checked by the registrar in a durable background
    activity with its own timeout, so a slow registrar is waited for rather than reported as "could not
    check". Poll `GET /v1/public/domains/searches/{search_id}` every `poll_after_ms` until `complete` is
    true; rows appear as each batch of names is answered. A name is `reason: availability_unknown` only
    after its background check has spent its whole budget. Availability tokens and prices are minted on
    every response, never stored.

    Args:
        currency (str | Unset):
        body (PublicDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSearchProgress | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> Response[DomainSearchProgress | Error]:
    """Start an asynchronous domain availability search.

     Starts an **asynchronous** availability search and answers `202` at once. The body is the same as
    `searchPublicDomains` and so are the validation, the fan-out cap, the selling rules and the rate
    limit (charged here, once). Every name the 60-second availability cache already knows is answered in
    `results`; every other name is in `pending` and is checked by the registrar in a durable background
    activity with its own timeout, so a slow registrar is waited for rather than reported as "could not
    check". Poll `GET /v1/public/domains/searches/{search_id}` every `poll_after_ms` until `complete` is
    true; rows appear as each batch of names is answered. A name is `reason: availability_unknown` only
    after its background check has spent its whole budget. Availability tokens and prices are minted on
    every response, never stored.

    Args:
        currency (str | Unset):
        body (PublicDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchProgress | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicDomainSearchRequest,
    currency: str | Unset = UNSET,
) -> DomainSearchProgress | Error | None:
    """Start an asynchronous domain availability search.

     Starts an **asynchronous** availability search and answers `202` at once. The body is the same as
    `searchPublicDomains` and so are the validation, the fan-out cap, the selling rules and the rate
    limit (charged here, once). Every name the 60-second availability cache already knows is answered in
    `results`; every other name is in `pending` and is checked by the registrar in a durable background
    activity with its own timeout, so a slow registrar is waited for rather than reported as "could not
    check". Poll `GET /v1/public/domains/searches/{search_id}` every `poll_after_ms` until `complete` is
    true; rows appear as each batch of names is answered. A name is `reason: availability_unknown` only
    after its background check has spent its whole budget. Availability tokens and prices are minted on
    every response, never stored.

    Args:
        currency (str | Unset):
        body (PublicDomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSearchProgress | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            currency=currency,
        )
    ).parsed
