from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.claim_connector_pairing_body import ClaimConnectorPairingBody
from ...models.claim_connector_pairing_response_201 import ClaimConnectorPairingResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ClaimConnectorPairingBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/connector/claim",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClaimConnectorPairingResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = ClaimConnectorPairingResponse201.from_dict(response.json())

        return response_201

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
) -> Response[ClaimConnectorPairingResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimConnectorPairingBody,
) -> Response[ClaimConnectorPairingResponse201 | Error]:
    """Redeem a pairing code — called by the Zinn® WordPress connector plugin.

     **Unauthenticated by necessity**: the caller is a WordPress plugin on the customer's own server,
    which has no session with us. The pairing code identifies the organisation, is single-use, and
    expires in thirty minutes. The credential it carries is verified against the site before anything is
    stored.

    Every invalid-code failure returns the same sentence, so a caller cannot use this endpoint to
    discover whether a code exists.

    Args:
        body (ClaimConnectorPairingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClaimConnectorPairingResponse201 | Error]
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
    body: ClaimConnectorPairingBody,
) -> ClaimConnectorPairingResponse201 | Error | None:
    """Redeem a pairing code — called by the Zinn® WordPress connector plugin.

     **Unauthenticated by necessity**: the caller is a WordPress plugin on the customer's own server,
    which has no session with us. The pairing code identifies the organisation, is single-use, and
    expires in thirty minutes. The credential it carries is verified against the site before anything is
    stored.

    Every invalid-code failure returns the same sentence, so a caller cannot use this endpoint to
    discover whether a code exists.

    Args:
        body (ClaimConnectorPairingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClaimConnectorPairingResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimConnectorPairingBody,
) -> Response[ClaimConnectorPairingResponse201 | Error]:
    """Redeem a pairing code — called by the Zinn® WordPress connector plugin.

     **Unauthenticated by necessity**: the caller is a WordPress plugin on the customer's own server,
    which has no session with us. The pairing code identifies the organisation, is single-use, and
    expires in thirty minutes. The credential it carries is verified against the site before anything is
    stored.

    Every invalid-code failure returns the same sentence, so a caller cannot use this endpoint to
    discover whether a code exists.

    Args:
        body (ClaimConnectorPairingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClaimConnectorPairingResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimConnectorPairingBody,
) -> ClaimConnectorPairingResponse201 | Error | None:
    """Redeem a pairing code — called by the Zinn® WordPress connector plugin.

     **Unauthenticated by necessity**: the caller is a WordPress plugin on the customer's own server,
    which has no session with us. The pairing code identifies the organisation, is single-use, and
    expires in thirty minutes. The credential it carries is verified against the site before anything is
    stored.

    Every invalid-code failure returns the same sentence, so a caller cannot use this endpoint to
    discover whether a code exists.

    Args:
        body (ClaimConnectorPairingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClaimConnectorPairingResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
