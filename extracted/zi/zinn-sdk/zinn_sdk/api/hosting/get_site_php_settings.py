from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_php_settings import SitePhpSettings
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/php-settings".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePhpSettings | None:
    if response.status_code == 200:
        response_200 = SitePhpSettings.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SitePhpSettings]:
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
) -> Response[Error | SitePhpSettings]:
    """Get a site's PHP extensions, php.ini settings and resource tier.

     Everything the site's PHP screen needs, in one read.

    `extensions` lists Tier 0 and Tier 1 as `locked: true` — always on, not a choice — alongside the
    Tier 2 extensions the customer may switch. They are **rendered rather than hidden** because "does
    this host have ImageMagick?" is one of the commonest pre-sales and migration questions there is, and
    an empty list answers it worse than a locked switch does.

    `ini` carries only the two customer-editable bands. The staff-only band (`disable_functions`,
    `open_basedir`, `sendmail_path`, `upload_tmp_dir`, `expose_php` and extension loading itself) is
    **absent from the payload**, not merely hidden by the panel: those directives are the per-site
    isolation boundary, and a customer who can edit `disable_functions` can re-enable `shell_exec`.

    Each capped directive carries `cap` — the ceiling this site's **plan** allows — so the panel can
    stop the control at the right place rather than let the customer type a value and meet a refusal.
    `cap_raised_by_support` and `override_expires_at` are how a staff override is made **visible to the
    customer**, which is one of the three properties `docs/204` §7a requires of one.

    `lve` reports the site's resource tier and what each limit does when it is reached. ⭐ `ep` is the
    one that emits `508 Resource Limit Is Reached` — a status code that names no resource, no number and
    no remedy, so a customer who meets it concludes the host is broken.

    `applied_at` is `null` when no settings have ever been pushed to the machine — a different fact from
    "pushed and confirmed", and the only one of the two that needs an engineer. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpSettings]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SitePhpSettings | None:
    """Get a site's PHP extensions, php.ini settings and resource tier.

     Everything the site's PHP screen needs, in one read.

    `extensions` lists Tier 0 and Tier 1 as `locked: true` — always on, not a choice — alongside the
    Tier 2 extensions the customer may switch. They are **rendered rather than hidden** because "does
    this host have ImageMagick?" is one of the commonest pre-sales and migration questions there is, and
    an empty list answers it worse than a locked switch does.

    `ini` carries only the two customer-editable bands. The staff-only band (`disable_functions`,
    `open_basedir`, `sendmail_path`, `upload_tmp_dir`, `expose_php` and extension loading itself) is
    **absent from the payload**, not merely hidden by the panel: those directives are the per-site
    isolation boundary, and a customer who can edit `disable_functions` can re-enable `shell_exec`.

    Each capped directive carries `cap` — the ceiling this site's **plan** allows — so the panel can
    stop the control at the right place rather than let the customer type a value and meet a refusal.
    `cap_raised_by_support` and `override_expires_at` are how a staff override is made **visible to the
    customer**, which is one of the three properties `docs/204` §7a requires of one.

    `lve` reports the site's resource tier and what each limit does when it is reached. ⭐ `ep` is the
    one that emits `508 Resource Limit Is Reached` — a status code that names no resource, no number and
    no remedy, so a customer who meets it concludes the host is broken.

    `applied_at` is `null` when no settings have ever been pushed to the machine — a different fact from
    "pushed and confirmed", and the only one of the two that needs an engineer. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpSettings
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SitePhpSettings]:
    """Get a site's PHP extensions, php.ini settings and resource tier.

     Everything the site's PHP screen needs, in one read.

    `extensions` lists Tier 0 and Tier 1 as `locked: true` — always on, not a choice — alongside the
    Tier 2 extensions the customer may switch. They are **rendered rather than hidden** because "does
    this host have ImageMagick?" is one of the commonest pre-sales and migration questions there is, and
    an empty list answers it worse than a locked switch does.

    `ini` carries only the two customer-editable bands. The staff-only band (`disable_functions`,
    `open_basedir`, `sendmail_path`, `upload_tmp_dir`, `expose_php` and extension loading itself) is
    **absent from the payload**, not merely hidden by the panel: those directives are the per-site
    isolation boundary, and a customer who can edit `disable_functions` can re-enable `shell_exec`.

    Each capped directive carries `cap` — the ceiling this site's **plan** allows — so the panel can
    stop the control at the right place rather than let the customer type a value and meet a refusal.
    `cap_raised_by_support` and `override_expires_at` are how a staff override is made **visible to the
    customer**, which is one of the three properties `docs/204` §7a requires of one.

    `lve` reports the site's resource tier and what each limit does when it is reached. ⭐ `ep` is the
    one that emits `508 Resource Limit Is Reached` — a status code that names no resource, no number and
    no remedy, so a customer who meets it concludes the host is broken.

    `applied_at` is `null` when no settings have ever been pushed to the machine — a different fact from
    "pushed and confirmed", and the only one of the two that needs an engineer. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpSettings]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SitePhpSettings | None:
    """Get a site's PHP extensions, php.ini settings and resource tier.

     Everything the site's PHP screen needs, in one read.

    `extensions` lists Tier 0 and Tier 1 as `locked: true` — always on, not a choice — alongside the
    Tier 2 extensions the customer may switch. They are **rendered rather than hidden** because "does
    this host have ImageMagick?" is one of the commonest pre-sales and migration questions there is, and
    an empty list answers it worse than a locked switch does.

    `ini` carries only the two customer-editable bands. The staff-only band (`disable_functions`,
    `open_basedir`, `sendmail_path`, `upload_tmp_dir`, `expose_php` and extension loading itself) is
    **absent from the payload**, not merely hidden by the panel: those directives are the per-site
    isolation boundary, and a customer who can edit `disable_functions` can re-enable `shell_exec`.

    Each capped directive carries `cap` — the ceiling this site's **plan** allows — so the panel can
    stop the control at the right place rather than let the customer type a value and meet a refusal.
    `cap_raised_by_support` and `override_expires_at` are how a staff override is made **visible to the
    customer**, which is one of the three properties `docs/204` §7a requires of one.

    `lve` reports the site's resource tier and what each limit does when it is reached. ⭐ `ep` is the
    one that emits `508 Resource Limit Is Reached` — a status code that names no resource, no number and
    no remedy, so a customer who meets it concludes the host is broken.

    `applied_at` is `null` when no settings have ever been pushed to the machine — a different fact from
    "pushed and confirmed", and the only one of the two that needs an engineer. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpSettings
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
