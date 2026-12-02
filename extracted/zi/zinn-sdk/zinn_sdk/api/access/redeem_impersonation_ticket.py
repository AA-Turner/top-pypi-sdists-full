from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.impersonation_redeem_request import ImpersonationRedeemRequest
from ...models.impersonation_redeemed import ImpersonationRedeemed
from ...types import Response


def _get_kwargs(
    *,
    body: ImpersonationRedeemRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/access/impersonation/redeem",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ImpersonationRedeemed | None:
    if response.status_code == 200:
        response_200 = ImpersonationRedeemed.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ImpersonationRedeemed]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ImpersonationRedeemRequest,
) -> Response[Error | ImpersonationRedeemed]:
    """Exchange a single-use impersonation ticket for a session token.

     Called by the customer dashboard when a staff member follows an `ImpersonationGrant.url`.
    **Unauthenticated by design** — the caller is the app at the instant it has no session, which is the
    whole point. Authorisation is the ticket: single-use, five minutes, 32 bytes of entropy, stored only
    as a SHA-256 digest, and bound to a grant a staff member is on the audit log for opening.

    Every refusal returns the same 401 message. Distinguishing "no such ticket" from "already redeemed"
    from "expired" would tell a caller which of their guesses was once real.

    Args:
        body (ImpersonationRedeemRequest): The single-use ticket from an ImpersonationGrant `url`
            fragment.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ImpersonationRedeemed]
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
    body: ImpersonationRedeemRequest,
) -> Error | ImpersonationRedeemed | None:
    """Exchange a single-use impersonation ticket for a session token.

     Called by the customer dashboard when a staff member follows an `ImpersonationGrant.url`.
    **Unauthenticated by design** — the caller is the app at the instant it has no session, which is the
    whole point. Authorisation is the ticket: single-use, five minutes, 32 bytes of entropy, stored only
    as a SHA-256 digest, and bound to a grant a staff member is on the audit log for opening.

    Every refusal returns the same 401 message. Distinguishing "no such ticket" from "already redeemed"
    from "expired" would tell a caller which of their guesses was once real.

    Args:
        body (ImpersonationRedeemRequest): The single-use ticket from an ImpersonationGrant `url`
            fragment.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ImpersonationRedeemed
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ImpersonationRedeemRequest,
) -> Response[Error | ImpersonationRedeemed]:
    """Exchange a single-use impersonation ticket for a session token.

     Called by the customer dashboard when a staff member follows an `ImpersonationGrant.url`.
    **Unauthenticated by design** — the caller is the app at the instant it has no session, which is the
    whole point. Authorisation is the ticket: single-use, five minutes, 32 bytes of entropy, stored only
    as a SHA-256 digest, and bound to a grant a staff member is on the audit log for opening.

    Every refusal returns the same 401 message. Distinguishing "no such ticket" from "already redeemed"
    from "expired" would tell a caller which of their guesses was once real.

    Args:
        body (ImpersonationRedeemRequest): The single-use ticket from an ImpersonationGrant `url`
            fragment.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ImpersonationRedeemed]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ImpersonationRedeemRequest,
) -> Error | ImpersonationRedeemed | None:
    """Exchange a single-use impersonation ticket for a session token.

     Called by the customer dashboard when a staff member follows an `ImpersonationGrant.url`.
    **Unauthenticated by design** — the caller is the app at the instant it has no session, which is the
    whole point. Authorisation is the ticket: single-use, five minutes, 32 bytes of entropy, stored only
    as a SHA-256 digest, and bound to a grant a staff member is on the audit log for opening.

    Every refusal returns the same 401 message. Distinguishing "no such ticket" from "already redeemed"
    from "expired" would tell a caller which of their guesses was once real.

    Args:
        body (ImpersonationRedeemRequest): The single-use ticket from an ImpersonationGrant `url`
            fragment.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ImpersonationRedeemed
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
