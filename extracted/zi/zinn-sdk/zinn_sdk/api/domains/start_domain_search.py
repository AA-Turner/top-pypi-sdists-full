from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_search_progress import DomainSearchProgress
from ...models.domain_search_request import DomainSearchRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DomainSearchRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/searches",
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
    body: DomainSearchRequest,
) -> Response[DomainSearchProgress | Error]:
    """Start an asynchronous domain availability search.

     Starts an **asynchronous** availability search and answers `202` at once. The body is the same as
    `searchDomains` and so are the validation, the fan-out cap, the selling rules and the rate limit
    (charged here, once). Every name the 60-second availability cache already knows is answered in
    `results`; every other name is in `pending` and is checked by the registrar in a durable background
    activity with its own timeout, so a slow registrar is waited for rather than reported as "could not
    check". Poll `GET /v1/domains/searches/{search_id}` every `poll_after_ms` until `complete` is true;
    rows appear as each batch of names is answered. A name is `reason: availability_unknown` only after
    its background check has spent its whole budget. Availability tokens and prices are minted on every
    response, never stored. Requires `sites.view`.

    Args:
        body (DomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchProgress | Error]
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
    body: DomainSearchRequest,
) -> DomainSearchProgress | Error | None:
    """Start an asynchronous domain availability search.

     Starts an **asynchronous** availability search and answers `202` at once. The body is the same as
    `searchDomains` and so are the validation, the fan-out cap, the selling rules and the rate limit
    (charged here, once). Every name the 60-second availability cache already knows is answered in
    `results`; every other name is in `pending` and is checked by the registrar in a durable background
    activity with its own timeout, so a slow registrar is waited for rather than reported as "could not
    check". Poll `GET /v1/domains/searches/{search_id}` every `poll_after_ms` until `complete` is true;
    rows appear as each batch of names is answered. A name is `reason: availability_unknown` only after
    its background check has spent its whole budget. Availability tokens and prices are minted on every
    response, never stored. Requires `sites.view`.

    Args:
        body (DomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSearchProgress | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainSearchRequest,
) -> Response[DomainSearchProgress | Error]:
    """Start an asynchronous domain availability search.

     Starts an **asynchronous** availability search and answers `202` at once. The body is the same as
    `searchDomains` and so are the validation, the fan-out cap, the selling rules and the rate limit
    (charged here, once). Every name the 60-second availability cache already knows is answered in
    `results`; every other name is in `pending` and is checked by the registrar in a durable background
    activity with its own timeout, so a slow registrar is waited for rather than reported as "could not
    check". Poll `GET /v1/domains/searches/{search_id}` every `poll_after_ms` until `complete` is true;
    rows appear as each batch of names is answered. A name is `reason: availability_unknown` only after
    its background check has spent its whole budget. Availability tokens and prices are minted on every
    response, never stored. Requires `sites.view`.

    Args:
        body (DomainSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchProgress | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DomainSearchRequest,
) -> DomainSearchProgress | Error | None:
    """Start an asynchronous domain availability search.

     Starts an **asynchronous** availability search and answers `202` at once. The body is the same as
    `searchDomains` and so are the validation, the fan-out cap, the selling rules and the rate limit
    (charged here, once). Every name the 60-second availability cache already knows is answered in
    `results`; every other name is in `pending` and is checked by the registrar in a durable background
    activity with its own timeout, so a slow registrar is waited for rather than reported as "could not
    check". Poll `GET /v1/domains/searches/{search_id}` every `poll_after_ms` until `complete` is true;
    rows appear as each batch of names is answered. A name is `reason: availability_unknown` only after
    its background check has spent its whole budget. Availability tokens and prices are minted on every
    response, never stored. Requires `sites.view`.

    Args:
        body (DomainSearchRequest):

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
        )
    ).parsed
