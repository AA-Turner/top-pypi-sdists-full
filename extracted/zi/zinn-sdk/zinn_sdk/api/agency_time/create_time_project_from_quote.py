from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_project_from_quote import TimeProjectFromQuote
from ...models.time_project_from_quote_result import TimeProjectFromQuoteResult
from ...types import Response


def _get_kwargs(
    *,
    body: TimeProjectFromQuote,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/time/projects/from-quote",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TimeProjectFromQuoteResult | None:
    if response.status_code == 200:
        response_200 = TimeProjectFromQuoteResult.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = TimeProjectFromQuoteResult.from_dict(response.json())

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
) -> Response[Error | TimeProjectFromQuoteResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TimeProjectFromQuote,
) -> Response[Error | TimeProjectFromQuoteResult]:
    """Start a project from a free-quote request.

     Zinn Digital®'s own organisation only (docs/670 §2). In one transaction: the requester becomes a
    client (found by e-mail, or created, carrying the request's country), a project board is opened with
    the brief, a time project is linked to both in the quoted currency, the quoted price becomes a
    fixed-price task, and the request is marked `won` — which is what stops the admin queue's charge
    conversion and the draft-from-quote invoice billing the same job again.

    Requires `agency.time.manage` in the organisation **and** the `quotes.manage` staff permission the
    admin queue requires. Idempotent per request: a second call returns the project the first one made,
    with `created: false`.

    Args:
        body (TimeProjectFromQuote):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeProjectFromQuoteResult]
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
    body: TimeProjectFromQuote,
) -> Error | TimeProjectFromQuoteResult | None:
    """Start a project from a free-quote request.

     Zinn Digital®'s own organisation only (docs/670 §2). In one transaction: the requester becomes a
    client (found by e-mail, or created, carrying the request's country), a project board is opened with
    the brief, a time project is linked to both in the quoted currency, the quoted price becomes a
    fixed-price task, and the request is marked `won` — which is what stops the admin queue's charge
    conversion and the draft-from-quote invoice billing the same job again.

    Requires `agency.time.manage` in the organisation **and** the `quotes.manage` staff permission the
    admin queue requires. Idempotent per request: a second call returns the project the first one made,
    with `created: false`.

    Args:
        body (TimeProjectFromQuote):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeProjectFromQuoteResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TimeProjectFromQuote,
) -> Response[Error | TimeProjectFromQuoteResult]:
    """Start a project from a free-quote request.

     Zinn Digital®'s own organisation only (docs/670 §2). In one transaction: the requester becomes a
    client (found by e-mail, or created, carrying the request's country), a project board is opened with
    the brief, a time project is linked to both in the quoted currency, the quoted price becomes a
    fixed-price task, and the request is marked `won` — which is what stops the admin queue's charge
    conversion and the draft-from-quote invoice billing the same job again.

    Requires `agency.time.manage` in the organisation **and** the `quotes.manage` staff permission the
    admin queue requires. Idempotent per request: a second call returns the project the first one made,
    with `created: false`.

    Args:
        body (TimeProjectFromQuote):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeProjectFromQuoteResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TimeProjectFromQuote,
) -> Error | TimeProjectFromQuoteResult | None:
    """Start a project from a free-quote request.

     Zinn Digital®'s own organisation only (docs/670 §2). In one transaction: the requester becomes a
    client (found by e-mail, or created, carrying the request's country), a project board is opened with
    the brief, a time project is linked to both in the quoted currency, the quoted price becomes a
    fixed-price task, and the request is marked `won` — which is what stops the admin queue's charge
    conversion and the draft-from-quote invoice billing the same job again.

    Requires `agency.time.manage` in the organisation **and** the `quotes.manage` staff permission the
    admin queue requires. Idempotent per request: a second call returns the project the first one made,
    with `created: false`.

    Args:
        body (TimeProjectFromQuote):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeProjectFromQuoteResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
