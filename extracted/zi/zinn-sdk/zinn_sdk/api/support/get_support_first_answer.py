from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.support_first_answer import SupportFirstAnswer
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/support/first-answer",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SupportFirstAnswer | None:
    if response.status_code == 200:
        response_200 = SupportFirstAnswer.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SupportFirstAnswer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SupportFirstAnswer]:
    """The published first-answer figure, measured from real tickets.

     P2b-040 (owner answer A096): the median time from a customer opening a ticket to the first answer
    they can read (the AI's or a person's, whichever came first), over customer-opened tickets of the
    last `window_days` days; staff-opened tickets are excluded. A platform-wide aggregate: no tenant's
    rows leave it. Cached ten minutes. `median_seconds` and `about_minutes` are `null` until `sample`
    reaches 10. This is a figure, never a promise of a person's reply. Any signed-in user may read it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportFirstAnswer]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SupportFirstAnswer | None:
    """The published first-answer figure, measured from real tickets.

     P2b-040 (owner answer A096): the median time from a customer opening a ticket to the first answer
    they can read (the AI's or a person's, whichever came first), over customer-opened tickets of the
    last `window_days` days; staff-opened tickets are excluded. A platform-wide aggregate: no tenant's
    rows leave it. Cached ten minutes. `median_seconds` and `about_minutes` are `null` until `sample`
    reaches 10. This is a figure, never a promise of a person's reply. Any signed-in user may read it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportFirstAnswer
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SupportFirstAnswer]:
    """The published first-answer figure, measured from real tickets.

     P2b-040 (owner answer A096): the median time from a customer opening a ticket to the first answer
    they can read (the AI's or a person's, whichever came first), over customer-opened tickets of the
    last `window_days` days; staff-opened tickets are excluded. A platform-wide aggregate: no tenant's
    rows leave it. Cached ten minutes. `median_seconds` and `about_minutes` are `null` until `sample`
    reaches 10. This is a figure, never a promise of a person's reply. Any signed-in user may read it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportFirstAnswer]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SupportFirstAnswer | None:
    """The published first-answer figure, measured from real tickets.

     P2b-040 (owner answer A096): the median time from a customer opening a ticket to the first answer
    they can read (the AI's or a person's, whichever came first), over customer-opened tickets of the
    last `window_days` days; staff-opened tickets are excluded. A platform-wide aggregate: no tenant's
    rows leave it. Cached ten minutes. `median_seconds` and `about_minutes` are `null` until `sample`
    reaches 10. This is a figure, never a promise of a person's reply. Any signed-in user may read it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportFirstAnswer
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
