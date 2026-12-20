from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_mail_sender_switch import SiteMailSenderSwitch
from ...models.site_mail_sender_switch_update import SiteMailSenderSwitchUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteMailSenderSwitchUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/sites/{site_id}/mail-sender".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMailSenderSwitch | None:
    if response.status_code == 200:
        response_200 = SiteMailSenderSwitch.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | SiteMailSenderSwitch]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMailSenderSwitchUpdate,
) -> Response[Error | SiteMailSenderSwitch]:
    """Turn own-domain website mail on or off for the site.

     Off: the site sends as the platform sending domain from now on (the records under
    `sitemail.<domain>` stay, unused). On: the site sends as its own domain once the records are in
    place and the DKIM key verifies. The site's server follows at once. Audited as
    `mail.site_sender.own_domain_on` / `mail.site_sender.own_domain_off`. Refused (422) before the
    site's mail has been set up. Requires `mail.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMailSenderSwitchUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSenderSwitch]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMailSenderSwitchUpdate,
) -> Error | SiteMailSenderSwitch | None:
    """Turn own-domain website mail on or off for the site.

     Off: the site sends as the platform sending domain from now on (the records under
    `sitemail.<domain>` stay, unused). On: the site sends as its own domain once the records are in
    place and the DKIM key verifies. The site's server follows at once. Audited as
    `mail.site_sender.own_domain_on` / `mail.site_sender.own_domain_off`. Refused (422) before the
    site's mail has been set up. Requires `mail.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMailSenderSwitchUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSenderSwitch
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMailSenderSwitchUpdate,
) -> Response[Error | SiteMailSenderSwitch]:
    """Turn own-domain website mail on or off for the site.

     Off: the site sends as the platform sending domain from now on (the records under
    `sitemail.<domain>` stay, unused). On: the site sends as its own domain once the records are in
    place and the DKIM key verifies. The site's server follows at once. Audited as
    `mail.site_sender.own_domain_on` / `mail.site_sender.own_domain_off`. Refused (422) before the
    site's mail has been set up. Requires `mail.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMailSenderSwitchUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSenderSwitch]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMailSenderSwitchUpdate,
) -> Error | SiteMailSenderSwitch | None:
    """Turn own-domain website mail on or off for the site.

     Off: the site sends as the platform sending domain from now on (the records under
    `sitemail.<domain>` stay, unused). On: the site sends as its own domain once the records are in
    place and the DKIM key verifies. The site's server follows at once. Audited as
    `mail.site_sender.own_domain_on` / `mail.site_sender.own_domain_off`. Refused (422) before the
    site's mail has been set up. Requires `mail.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMailSenderSwitchUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSenderSwitch
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
