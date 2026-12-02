from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.index_monitoring import IndexMonitoring
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/index-monitoring",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | IndexMonitoring | None:
    if response.status_code == 200:
        response_200 = IndexMonitoring.from_dict(response.json())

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
) -> Response[Error | IndexMonitoring]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | IndexMonitoring]:
    """What this organisation monitors for search indexing, and what it may add.

     Both paid indexing allowances, and every target being monitored, in one call.

    There are **three** indexing positions and only two of them have a row here. A site hosted with us
    has its whole-site check included free on every plan and appears in no list — that is what makes it
    free rather than discounted, and it is why `sections.used` can be `0` on an account that is checking
    fifty sites. A `section` target is a page or path prefix within a site, on top of that free check.
    An `external_site` target is a whole website hosted somewhere else, billed monthly per site.

    ⛔ Each allowance is returned with its **denominator** as well as its remainder. A bare "3 remaining"
    reads identically on an account with an allowance of 3 and nothing used, and on one with an
    allowance of 100 — and a client that renders only the remainder cannot tell a customer whether
    buying more would help.

    ⛔ `indexed` on a target is **three-valued**. `false` means the provider answered and does not list
    the page; `null` means no reading exists yet, or the row is beyond the current allowance and the
    sweep is not checking it. A client that renders `null` as `false` reports a customer's pages as
    deindexed on the morning their card expires. `monitored` is the field that says which of those two a
    `null` is.

    Never calls the upstream provider, so it is free to render and poll.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IndexMonitoring]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | IndexMonitoring | None:
    """What this organisation monitors for search indexing, and what it may add.

     Both paid indexing allowances, and every target being monitored, in one call.

    There are **three** indexing positions and only two of them have a row here. A site hosted with us
    has its whole-site check included free on every plan and appears in no list — that is what makes it
    free rather than discounted, and it is why `sections.used` can be `0` on an account that is checking
    fifty sites. A `section` target is a page or path prefix within a site, on top of that free check.
    An `external_site` target is a whole website hosted somewhere else, billed monthly per site.

    ⛔ Each allowance is returned with its **denominator** as well as its remainder. A bare "3 remaining"
    reads identically on an account with an allowance of 3 and nothing used, and on one with an
    allowance of 100 — and a client that renders only the remainder cannot tell a customer whether
    buying more would help.

    ⛔ `indexed` on a target is **three-valued**. `false` means the provider answered and does not list
    the page; `null` means no reading exists yet, or the row is beyond the current allowance and the
    sweep is not checking it. A client that renders `null` as `false` reports a customer's pages as
    deindexed on the morning their card expires. `monitored` is the field that says which of those two a
    `null` is.

    Never calls the upstream provider, so it is free to render and poll.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IndexMonitoring
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | IndexMonitoring]:
    """What this organisation monitors for search indexing, and what it may add.

     Both paid indexing allowances, and every target being monitored, in one call.

    There are **three** indexing positions and only two of them have a row here. A site hosted with us
    has its whole-site check included free on every plan and appears in no list — that is what makes it
    free rather than discounted, and it is why `sections.used` can be `0` on an account that is checking
    fifty sites. A `section` target is a page or path prefix within a site, on top of that free check.
    An `external_site` target is a whole website hosted somewhere else, billed monthly per site.

    ⛔ Each allowance is returned with its **denominator** as well as its remainder. A bare "3 remaining"
    reads identically on an account with an allowance of 3 and nothing used, and on one with an
    allowance of 100 — and a client that renders only the remainder cannot tell a customer whether
    buying more would help.

    ⛔ `indexed` on a target is **three-valued**. `false` means the provider answered and does not list
    the page; `null` means no reading exists yet, or the row is beyond the current allowance and the
    sweep is not checking it. A client that renders `null` as `false` reports a customer's pages as
    deindexed on the morning their card expires. `monitored` is the field that says which of those two a
    `null` is.

    Never calls the upstream provider, so it is free to render and poll.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IndexMonitoring]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | IndexMonitoring | None:
    """What this organisation monitors for search indexing, and what it may add.

     Both paid indexing allowances, and every target being monitored, in one call.

    There are **three** indexing positions and only two of them have a row here. A site hosted with us
    has its whole-site check included free on every plan and appears in no list — that is what makes it
    free rather than discounted, and it is why `sections.used` can be `0` on an account that is checking
    fifty sites. A `section` target is a page or path prefix within a site, on top of that free check.
    An `external_site` target is a whole website hosted somewhere else, billed monthly per site.

    ⛔ Each allowance is returned with its **denominator** as well as its remainder. A bare "3 remaining"
    reads identically on an account with an allowance of 3 and nothing used, and on one with an
    allowance of 100 — and a client that renders only the remainder cannot tell a customer whether
    buying more would help.

    ⛔ `indexed` on a target is **three-valued**. `false` means the provider answered and does not list
    the page; `null` means no reading exists yet, or the row is beyond the current allowance and the
    sweep is not checking it. A client that renders `null` as `false` reports a customer's pages as
    deindexed on the morning their card expires. `monitored` is the field that says which of those two a
    `null` is.

    Never calls the upstream provider, so it is free to render and poll.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IndexMonitoring
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
