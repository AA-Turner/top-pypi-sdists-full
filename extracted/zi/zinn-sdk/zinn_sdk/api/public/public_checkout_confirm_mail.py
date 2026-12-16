from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_confirm_mail import PublicConfirmMail
from ...models.public_confirm_mail_request import PublicConfirmMailRequest
from ...types import Response


def _get_kwargs(
    *,
    body: PublicConfirmMailRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/checkout/confirm-mail",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicConfirmMail | None:
    if response.status_code == 200:
        response_200 = PublicConfirmMail.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | PublicConfirmMail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicConfirmMailRequest,
) -> Response[Error | PublicConfirmMail]:
    """Show, resend or correct the address a new trial's Continue mail went to.

     Sign-up car B (owner, 2026-12-14). The trial waiting screen's "Send again" and "Wrong address?
    Change it". Authorised by the `status_token` the checkout returned, sent in the BODY. Allowed only
    for a card-free order placed in the last 7 days, for the account that order created (a member of
    that org only), and only while that account is unconfirmed AND has no password; anything else is
    `409`. `show` returns the address; `resend` mails the Continue link again (3 an hour per order);
    `change` moves the address, still unconfirmed, audits it and mails the new one (3 a day per order).
    Changing the address kills every Continue link sent to the old one. Car D: `code` checks the 6-digit
    code the same mail carries (10 tries an hour per order; a wrong or used code is `409`) and returns
    `next`, the one-use link that confirms the address and signs in. A forged, foreign or unknown token
    and a missing order are the same `404`.

    Args:
        body (PublicConfirmMailRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicConfirmMail]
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
    body: PublicConfirmMailRequest,
) -> Error | PublicConfirmMail | None:
    """Show, resend or correct the address a new trial's Continue mail went to.

     Sign-up car B (owner, 2026-12-14). The trial waiting screen's "Send again" and "Wrong address?
    Change it". Authorised by the `status_token` the checkout returned, sent in the BODY. Allowed only
    for a card-free order placed in the last 7 days, for the account that order created (a member of
    that org only), and only while that account is unconfirmed AND has no password; anything else is
    `409`. `show` returns the address; `resend` mails the Continue link again (3 an hour per order);
    `change` moves the address, still unconfirmed, audits it and mails the new one (3 a day per order).
    Changing the address kills every Continue link sent to the old one. Car D: `code` checks the 6-digit
    code the same mail carries (10 tries an hour per order; a wrong or used code is `409`) and returns
    `next`, the one-use link that confirms the address and signs in. A forged, foreign or unknown token
    and a missing order are the same `404`.

    Args:
        body (PublicConfirmMailRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicConfirmMail
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicConfirmMailRequest,
) -> Response[Error | PublicConfirmMail]:
    """Show, resend or correct the address a new trial's Continue mail went to.

     Sign-up car B (owner, 2026-12-14). The trial waiting screen's "Send again" and "Wrong address?
    Change it". Authorised by the `status_token` the checkout returned, sent in the BODY. Allowed only
    for a card-free order placed in the last 7 days, for the account that order created (a member of
    that org only), and only while that account is unconfirmed AND has no password; anything else is
    `409`. `show` returns the address; `resend` mails the Continue link again (3 an hour per order);
    `change` moves the address, still unconfirmed, audits it and mails the new one (3 a day per order).
    Changing the address kills every Continue link sent to the old one. Car D: `code` checks the 6-digit
    code the same mail carries (10 tries an hour per order; a wrong or used code is `409`) and returns
    `next`, the one-use link that confirms the address and signs in. A forged, foreign or unknown token
    and a missing order are the same `404`.

    Args:
        body (PublicConfirmMailRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicConfirmMail]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicConfirmMailRequest,
) -> Error | PublicConfirmMail | None:
    """Show, resend or correct the address a new trial's Continue mail went to.

     Sign-up car B (owner, 2026-12-14). The trial waiting screen's "Send again" and "Wrong address?
    Change it". Authorised by the `status_token` the checkout returned, sent in the BODY. Allowed only
    for a card-free order placed in the last 7 days, for the account that order created (a member of
    that org only), and only while that account is unconfirmed AND has no password; anything else is
    `409`. `show` returns the address; `resend` mails the Continue link again (3 an hour per order);
    `change` moves the address, still unconfirmed, audits it and mails the new one (3 a day per order).
    Changing the address kills every Continue link sent to the old one. Car D: `code` checks the 6-digit
    code the same mail carries (10 tries an hour per order; a wrong or used code is `409`) and returns
    `next`, the one-use link that confirms the address and signs in. A forged, foreign or unknown token
    and a missing order are the same `404`.

    Args:
        body (PublicConfirmMailRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicConfirmMail
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
