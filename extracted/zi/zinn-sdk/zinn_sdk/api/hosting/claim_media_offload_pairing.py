from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.claim_media_offload_pairing_body import ClaimMediaOffloadPairingBody
from ...models.claim_media_offload_pairing_response_201 import ClaimMediaOffloadPairingResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ClaimMediaOffloadPairingBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/media-offload/claim",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClaimMediaOffloadPairingResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = ClaimMediaOffloadPairingResponse201.from_dict(response.json())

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
) -> Response[ClaimMediaOffloadPairingResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimMediaOffloadPairingBody,
) -> Response[ClaimMediaOffloadPairingResponse201 | Error]:
    """The WordPress plugin, redeeming a pairing code for a scoped token.

     Called by the Zinn® Media Offload plugin on a customer's WordPress server. **This endpoint is
    unauthenticated**: the caller has no session with us and can name no organisation — the pairing code
    is what names it.

    Every failure — an expired code, an already-claimed code and a code that never existed — returns the
    same `422`. Distinguishing them would confirm to a caller that a guessed code exists, which is the
    only thing between them and another organisation's storage.

    Args:
        body (ClaimMediaOffloadPairingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClaimMediaOffloadPairingResponse201 | Error]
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
    body: ClaimMediaOffloadPairingBody,
) -> ClaimMediaOffloadPairingResponse201 | Error | None:
    """The WordPress plugin, redeeming a pairing code for a scoped token.

     Called by the Zinn® Media Offload plugin on a customer's WordPress server. **This endpoint is
    unauthenticated**: the caller has no session with us and can name no organisation — the pairing code
    is what names it.

    Every failure — an expired code, an already-claimed code and a code that never existed — returns the
    same `422`. Distinguishing them would confirm to a caller that a guessed code exists, which is the
    only thing between them and another organisation's storage.

    Args:
        body (ClaimMediaOffloadPairingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClaimMediaOffloadPairingResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimMediaOffloadPairingBody,
) -> Response[ClaimMediaOffloadPairingResponse201 | Error]:
    """The WordPress plugin, redeeming a pairing code for a scoped token.

     Called by the Zinn® Media Offload plugin on a customer's WordPress server. **This endpoint is
    unauthenticated**: the caller has no session with us and can name no organisation — the pairing code
    is what names it.

    Every failure — an expired code, an already-claimed code and a code that never existed — returns the
    same `422`. Distinguishing them would confirm to a caller that a guessed code exists, which is the
    only thing between them and another organisation's storage.

    Args:
        body (ClaimMediaOffloadPairingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClaimMediaOffloadPairingResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimMediaOffloadPairingBody,
) -> ClaimMediaOffloadPairingResponse201 | Error | None:
    """The WordPress plugin, redeeming a pairing code for a scoped token.

     Called by the Zinn® Media Offload plugin on a customer's WordPress server. **This endpoint is
    unauthenticated**: the caller has no session with us and can name no organisation — the pairing code
    is what names it.

    Every failure — an expired code, an already-claimed code and a code that never existed — returns the
    same `422`. Distinguishing them would confirm to a caller that a guessed code exists, which is the
    only thing between them and another organisation's storage.

    Args:
        body (ClaimMediaOffloadPairingBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClaimMediaOffloadPairingResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
