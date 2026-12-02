from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ticket_deflection import TicketDeflection
from ...models.ticket_deflection_request import TicketDeflectionRequest
from ...types import Response


def _get_kwargs(
    *,
    body: TicketDeflectionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/tickets/deflect",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TicketDeflection | None:
    if response.status_code == 200:
        response_200 = TicketDeflection.from_dict(response.json())

        return response_200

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
) -> Response[Error | TicketDeflection]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TicketDeflectionRequest,
) -> Response[Error | TicketDeflection]:
    """Knowledge-base articles and a live diagnosis, before a ticket is opened.

     The KB + AI in front of the ticket form (#2661). Given what the customer has typed so far, returns
    matching published KB articles and — when a site is named — findings from live checks against it,
    including whether its nameservers still point at us.

    ⛔ This never refuses to open a ticket and must never be made to. Everything it returns is offered;
    the form's submit button is unaffected. Requires `tickets.reply`.

    ⛔ `checks_incomplete` is `true` when a check could not run. "We found nothing wrong" and "we could
    not look" are different answers and the client must render them differently.

    Args:
        body (TicketDeflectionRequest): What the customer has typed so far. Every field is
            optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketDeflection]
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
    body: TicketDeflectionRequest,
) -> Error | TicketDeflection | None:
    """Knowledge-base articles and a live diagnosis, before a ticket is opened.

     The KB + AI in front of the ticket form (#2661). Given what the customer has typed so far, returns
    matching published KB articles and — when a site is named — findings from live checks against it,
    including whether its nameservers still point at us.

    ⛔ This never refuses to open a ticket and must never be made to. Everything it returns is offered;
    the form's submit button is unaffected. Requires `tickets.reply`.

    ⛔ `checks_incomplete` is `true` when a check could not run. "We found nothing wrong" and "we could
    not look" are different answers and the client must render them differently.

    Args:
        body (TicketDeflectionRequest): What the customer has typed so far. Every field is
            optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketDeflection
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TicketDeflectionRequest,
) -> Response[Error | TicketDeflection]:
    """Knowledge-base articles and a live diagnosis, before a ticket is opened.

     The KB + AI in front of the ticket form (#2661). Given what the customer has typed so far, returns
    matching published KB articles and — when a site is named — findings from live checks against it,
    including whether its nameservers still point at us.

    ⛔ This never refuses to open a ticket and must never be made to. Everything it returns is offered;
    the form's submit button is unaffected. Requires `tickets.reply`.

    ⛔ `checks_incomplete` is `true` when a check could not run. "We found nothing wrong" and "we could
    not look" are different answers and the client must render them differently.

    Args:
        body (TicketDeflectionRequest): What the customer has typed so far. Every field is
            optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketDeflection]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TicketDeflectionRequest,
) -> Error | TicketDeflection | None:
    """Knowledge-base articles and a live diagnosis, before a ticket is opened.

     The KB + AI in front of the ticket form (#2661). Given what the customer has typed so far, returns
    matching published KB articles and — when a site is named — findings from live checks against it,
    including whether its nameservers still point at us.

    ⛔ This never refuses to open a ticket and must never be made to. Everything it returns is offered;
    the form's submit button is unaffected. Requires `tickets.reply`.

    ⛔ `checks_incomplete` is `true` when a check could not run. "We found nothing wrong" and "we could
    not look" are different answers and the client must render them differently.

    Args:
        body (TicketDeflectionRequest): What the customer has typed so far. Every field is
            optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketDeflection
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
