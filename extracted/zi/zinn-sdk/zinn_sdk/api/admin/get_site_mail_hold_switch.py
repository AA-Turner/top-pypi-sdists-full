from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_mail_hold_switch import SiteMailHoldSwitch
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mail/site-mail-hold",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMailHoldSwitch | None:
    if response.status_code == 200:
        response_200 = SiteMailHoldSwitch.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteMailHoldSwitch]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMailHoldSwitch]:
    """Is the relay holding website mail that fails the spam check or a site's daily cap? (staff)

     #8822 (docs/947 §10). The relay scores every website message (`site-*` identity) with rspamd and
    counts each site's messages per UTC day. `armed: true`: a message scoring at or above `threshold`,
    or past `day_cap` for its site that day, is HELD — the relay answers 451 and the message waits in
    the site's own queue on its box (retried every 5 minutes for 5 days, released by staff). `armed:
    false`: it only measures and reports what it would hold. Read from the relay on every call; an
    unreachable relay is a 503, never "off". Requires staff + `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailHoldSwitch]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMailHoldSwitch | None:
    """Is the relay holding website mail that fails the spam check or a site's daily cap? (staff)

     #8822 (docs/947 §10). The relay scores every website message (`site-*` identity) with rspamd and
    counts each site's messages per UTC day. `armed: true`: a message scoring at or above `threshold`,
    or past `day_cap` for its site that day, is HELD — the relay answers 451 and the message waits in
    the site's own queue on its box (retried every 5 minutes for 5 days, released by staff). `armed:
    false`: it only measures and reports what it would hold. Read from the relay on every call; an
    unreachable relay is a 503, never "off". Requires staff + `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailHoldSwitch
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMailHoldSwitch]:
    """Is the relay holding website mail that fails the spam check or a site's daily cap? (staff)

     #8822 (docs/947 §10). The relay scores every website message (`site-*` identity) with rspamd and
    counts each site's messages per UTC day. `armed: true`: a message scoring at or above `threshold`,
    or past `day_cap` for its site that day, is HELD — the relay answers 451 and the message waits in
    the site's own queue on its box (retried every 5 minutes for 5 days, released by staff). `armed:
    false`: it only measures and reports what it would hold. Read from the relay on every call; an
    unreachable relay is a 503, never "off". Requires staff + `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailHoldSwitch]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMailHoldSwitch | None:
    """Is the relay holding website mail that fails the spam check or a site's daily cap? (staff)

     #8822 (docs/947 §10). The relay scores every website message (`site-*` identity) with rspamd and
    counts each site's messages per UTC day. `armed: true`: a message scoring at or above `threshold`,
    or past `day_cap` for its site that day, is HELD — the relay answers 451 and the message waits in
    the site's own queue on its box (retried every 5 minutes for 5 days, released by staff). `armed:
    false`: it only measures and reports what it would hold. Read from the relay on every call; an
    unreachable relay is a 503, never "off". Requires staff + `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailHoldSwitch
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
