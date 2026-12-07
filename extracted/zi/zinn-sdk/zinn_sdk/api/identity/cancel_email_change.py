from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cancel_email_change_body import CancelEmailChangeBody
from ...models.cancel_email_change_response_200 import CancelEmailChangeResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CancelEmailChangeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/account/email-change/cancel",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CancelEmailChangeResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = CancelEmailChangeResponse200.from_dict(response.json())

        return response_200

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
) -> Response[CancelEmailChangeResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CancelEmailChangeBody,
) -> Response[CancelEmailChangeResponse200 | Error]:
    """Cancel a pending e-mail change from the link mailed to the current address.

     ANS-098 ("this wasn't me"). Unauthenticated: the token in the link is the credential, rate limited
    per IP. The first use cancels the pending change, locks e-mail changes on the account (a stored lock
    with an expiry, which staff can lift from the admin console) and opens a support ticket. Audited as
    `account.email_change_cancelled`. `status` is `cancelled` (also on a repeat use) or `invalid`
    (unknown or expired token).

    Args:
        body (CancelEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CancelEmailChangeResponse200 | Error]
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
    body: CancelEmailChangeBody,
) -> CancelEmailChangeResponse200 | Error | None:
    """Cancel a pending e-mail change from the link mailed to the current address.

     ANS-098 ("this wasn't me"). Unauthenticated: the token in the link is the credential, rate limited
    per IP. The first use cancels the pending change, locks e-mail changes on the account (a stored lock
    with an expiry, which staff can lift from the admin console) and opens a support ticket. Audited as
    `account.email_change_cancelled`. `status` is `cancelled` (also on a repeat use) or `invalid`
    (unknown or expired token).

    Args:
        body (CancelEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CancelEmailChangeResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CancelEmailChangeBody,
) -> Response[CancelEmailChangeResponse200 | Error]:
    """Cancel a pending e-mail change from the link mailed to the current address.

     ANS-098 ("this wasn't me"). Unauthenticated: the token in the link is the credential, rate limited
    per IP. The first use cancels the pending change, locks e-mail changes on the account (a stored lock
    with an expiry, which staff can lift from the admin console) and opens a support ticket. Audited as
    `account.email_change_cancelled`. `status` is `cancelled` (also on a repeat use) or `invalid`
    (unknown or expired token).

    Args:
        body (CancelEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CancelEmailChangeResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CancelEmailChangeBody,
) -> CancelEmailChangeResponse200 | Error | None:
    """Cancel a pending e-mail change from the link mailed to the current address.

     ANS-098 ("this wasn't me"). Unauthenticated: the token in the link is the credential, rate limited
    per IP. The first use cancels the pending change, locks e-mail changes on the account (a stored lock
    with an expiry, which staff can lift from the admin console) and opens a support ticket. Audited as
    `account.email_change_cancelled`. `status` is `cancelled` (also on a repeat use) or `invalid`
    (unknown or expired token).

    Args:
        body (CancelEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CancelEmailChangeResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
