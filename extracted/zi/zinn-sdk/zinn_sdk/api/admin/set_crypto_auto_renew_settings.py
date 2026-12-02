from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.crypto_auto_renew_settings import CryptoAutoRenewSettings
from ...models.error import Error
from ...models.set_crypto_auto_renew_settings_body import SetCryptoAutoRenewSettingsBody
from ...types import Response


def _get_kwargs(
    *,
    body: SetCryptoAutoRenewSettingsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/crypto-auto-renew/settings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CryptoAutoRenewSettings | Error | None:
    if response.status_code == 200:
        response_200 = CryptoAutoRenewSettings.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CryptoAutoRenewSettings | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetCryptoAutoRenewSettingsBody,
) -> Response[CryptoAutoRenewSettings | Error]:
    """Switch crypto auto-renew on or off for the platform (staff).

     While off, customers cannot choose crypto auto-renew and the dashboard hides it, so a deploy can
    never be the moment NOWPayments first e-mails a customer. Audited. Requires staff +
    `billing.payment.manage`.

    Args:
        body (SetCryptoAutoRenewSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CryptoAutoRenewSettings | Error]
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
    body: SetCryptoAutoRenewSettingsBody,
) -> CryptoAutoRenewSettings | Error | None:
    """Switch crypto auto-renew on or off for the platform (staff).

     While off, customers cannot choose crypto auto-renew and the dashboard hides it, so a deploy can
    never be the moment NOWPayments first e-mails a customer. Audited. Requires staff +
    `billing.payment.manage`.

    Args:
        body (SetCryptoAutoRenewSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CryptoAutoRenewSettings | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetCryptoAutoRenewSettingsBody,
) -> Response[CryptoAutoRenewSettings | Error]:
    """Switch crypto auto-renew on or off for the platform (staff).

     While off, customers cannot choose crypto auto-renew and the dashboard hides it, so a deploy can
    never be the moment NOWPayments first e-mails a customer. Audited. Requires staff +
    `billing.payment.manage`.

    Args:
        body (SetCryptoAutoRenewSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CryptoAutoRenewSettings | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetCryptoAutoRenewSettingsBody,
) -> CryptoAutoRenewSettings | Error | None:
    """Switch crypto auto-renew on or off for the platform (staff).

     While off, customers cannot choose crypto auto-renew and the dashboard hides it, so a deploy can
    never be the moment NOWPayments first e-mails a customer. Audited. Requires staff +
    `billing.payment.manage`.

    Args:
        body (SetCryptoAutoRenewSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CryptoAutoRenewSettings | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
