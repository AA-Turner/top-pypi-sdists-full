from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.unsubscribe_from_campaigns_body import UnsubscribeFromCampaignsBody
from ...models.unsubscribe_from_campaigns_response_200 import UnsubscribeFromCampaignsResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: UnsubscribeFromCampaignsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/campaigns/unsubscribe",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UnsubscribeFromCampaignsResponse200 | None:
    if response.status_code == 200:
        response_200 = UnsubscribeFromCampaignsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UnsubscribeFromCampaignsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UnsubscribeFromCampaignsBody,
) -> Response[Error | UnsubscribeFromCampaignsResponse200]:
    """Leave a marketing list. No account needed.

     The link in the footer of every marketing message, and the target of the one-click `List-
    Unsubscribe-Post` header (RFC 8058).

    ⛔ Deliberately unauthenticated: somebody leaving a marketing list has no reason to sign in first,
    and a one-click unsubscribe is submitted by the mail client itself with no session at all. The
    authorization is the SIGNATURE on the token, which names the address it may act on, so it cannot be
    replayed against anybody else. Nothing is read from the request beyond the token.

    The token does not expire. A message read a year later must still unsubscribe.

    Always `200` for a validly-signed token, including one naming an address we have never seen —
    distinguishing the two would make this an address-enumeration oracle, and the outcome is identical
    either way.

    Args:
        body (UnsubscribeFromCampaignsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UnsubscribeFromCampaignsResponse200]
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
    body: UnsubscribeFromCampaignsBody,
) -> Error | UnsubscribeFromCampaignsResponse200 | None:
    """Leave a marketing list. No account needed.

     The link in the footer of every marketing message, and the target of the one-click `List-
    Unsubscribe-Post` header (RFC 8058).

    ⛔ Deliberately unauthenticated: somebody leaving a marketing list has no reason to sign in first,
    and a one-click unsubscribe is submitted by the mail client itself with no session at all. The
    authorization is the SIGNATURE on the token, which names the address it may act on, so it cannot be
    replayed against anybody else. Nothing is read from the request beyond the token.

    The token does not expire. A message read a year later must still unsubscribe.

    Always `200` for a validly-signed token, including one naming an address we have never seen —
    distinguishing the two would make this an address-enumeration oracle, and the outcome is identical
    either way.

    Args:
        body (UnsubscribeFromCampaignsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UnsubscribeFromCampaignsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UnsubscribeFromCampaignsBody,
) -> Response[Error | UnsubscribeFromCampaignsResponse200]:
    """Leave a marketing list. No account needed.

     The link in the footer of every marketing message, and the target of the one-click `List-
    Unsubscribe-Post` header (RFC 8058).

    ⛔ Deliberately unauthenticated: somebody leaving a marketing list has no reason to sign in first,
    and a one-click unsubscribe is submitted by the mail client itself with no session at all. The
    authorization is the SIGNATURE on the token, which names the address it may act on, so it cannot be
    replayed against anybody else. Nothing is read from the request beyond the token.

    The token does not expire. A message read a year later must still unsubscribe.

    Always `200` for a validly-signed token, including one naming an address we have never seen —
    distinguishing the two would make this an address-enumeration oracle, and the outcome is identical
    either way.

    Args:
        body (UnsubscribeFromCampaignsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UnsubscribeFromCampaignsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UnsubscribeFromCampaignsBody,
) -> Error | UnsubscribeFromCampaignsResponse200 | None:
    """Leave a marketing list. No account needed.

     The link in the footer of every marketing message, and the target of the one-click `List-
    Unsubscribe-Post` header (RFC 8058).

    ⛔ Deliberately unauthenticated: somebody leaving a marketing list has no reason to sign in first,
    and a one-click unsubscribe is submitted by the mail client itself with no session at all. The
    authorization is the SIGNATURE on the token, which names the address it may act on, so it cannot be
    replayed against anybody else. Nothing is read from the request beyond the token.

    The token does not expire. A message read a year later must still unsubscribe.

    Always `200` for a validly-signed token, including one naming an address we have never seen —
    distinguishing the two would make this an address-enumeration oracle, and the outcome is identical
    either way.

    Args:
        body (UnsubscribeFromCampaignsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UnsubscribeFromCampaignsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
