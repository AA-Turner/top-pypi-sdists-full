from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_php_hardening import SitePhpHardening
from ...models.site_php_hardening_update import SitePhpHardeningUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SitePhpHardeningUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/php-hardening".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePhpHardening | None:
    if response.status_code == 200:
        response_200 = SitePhpHardening.from_dict(response.json())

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
) -> Response[Error | SitePhpHardening]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SitePhpHardeningUpdate,
) -> Response[Error | SitePhpHardening]:
    """Turn runtime hardening on or off for one site.

     **Staff only** (`hosting.php.manage`), and deliberately not a customer control. `docs/204` §7 puts
    extension loading itself in the staff band because a customer who can edit `disable_functions` can
    re-enable `shell_exec`; a customer who could switch their own hardening off is the same hole with a
    friendlier button, and an attacker holding their login would press it first.

    `reason` is **required when disabling** and ignored when enabling. The asymmetry is the point:
    turning a security control off is a suppression, and a suppression must name the fact it rests on —
    the one thing certain about an incident switch is that the incident ends and the switch does not.
    Turning it back on restores the ruled default and needs no justification.

    The change is pushed to the machine **inside this request** and read back from within the account's
    own CageFS view, so a `200` is a statement about the customer's interpreter rather than about our
    database. A `422` means the box did not agree and nothing has been left half-applied.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpHardeningUpdate): Turn runtime hardening on or off for one site. Example:
            {'enabled': False, 'reason': "the client's upload plugin moves a .php template into
            place"}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpHardening]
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
    client: AuthenticatedClient,
    body: SitePhpHardeningUpdate,
) -> Error | SitePhpHardening | None:
    """Turn runtime hardening on or off for one site.

     **Staff only** (`hosting.php.manage`), and deliberately not a customer control. `docs/204` §7 puts
    extension loading itself in the staff band because a customer who can edit `disable_functions` can
    re-enable `shell_exec`; a customer who could switch their own hardening off is the same hole with a
    friendlier button, and an attacker holding their login would press it first.

    `reason` is **required when disabling** and ignored when enabling. The asymmetry is the point:
    turning a security control off is a suppression, and a suppression must name the fact it rests on —
    the one thing certain about an incident switch is that the incident ends and the switch does not.
    Turning it back on restores the ruled default and needs no justification.

    The change is pushed to the machine **inside this request** and read back from within the account's
    own CageFS view, so a `200` is a statement about the customer's interpreter rather than about our
    database. A `422` means the box did not agree and nothing has been left half-applied.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpHardeningUpdate): Turn runtime hardening on or off for one site. Example:
            {'enabled': False, 'reason': "the client's upload plugin moves a .php template into
            place"}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpHardening
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: SitePhpHardeningUpdate,
) -> Response[Error | SitePhpHardening]:
    """Turn runtime hardening on or off for one site.

     **Staff only** (`hosting.php.manage`), and deliberately not a customer control. `docs/204` §7 puts
    extension loading itself in the staff band because a customer who can edit `disable_functions` can
    re-enable `shell_exec`; a customer who could switch their own hardening off is the same hole with a
    friendlier button, and an attacker holding their login would press it first.

    `reason` is **required when disabling** and ignored when enabling. The asymmetry is the point:
    turning a security control off is a suppression, and a suppression must name the fact it rests on —
    the one thing certain about an incident switch is that the incident ends and the switch does not.
    Turning it back on restores the ruled default and needs no justification.

    The change is pushed to the machine **inside this request** and read back from within the account's
    own CageFS view, so a `200` is a statement about the customer's interpreter rather than about our
    database. A `422` means the box did not agree and nothing has been left half-applied.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpHardeningUpdate): Turn runtime hardening on or off for one site. Example:
            {'enabled': False, 'reason': "the client's upload plugin moves a .php template into
            place"}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpHardening]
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
    client: AuthenticatedClient,
    body: SitePhpHardeningUpdate,
) -> Error | SitePhpHardening | None:
    """Turn runtime hardening on or off for one site.

     **Staff only** (`hosting.php.manage`), and deliberately not a customer control. `docs/204` §7 puts
    extension loading itself in the staff band because a customer who can edit `disable_functions` can
    re-enable `shell_exec`; a customer who could switch their own hardening off is the same hole with a
    friendlier button, and an attacker holding their login would press it first.

    `reason` is **required when disabling** and ignored when enabling. The asymmetry is the point:
    turning a security control off is a suppression, and a suppression must name the fact it rests on —
    the one thing certain about an incident switch is that the incident ends and the switch does not.
    Turning it back on restores the ruled default and needs no justification.

    The change is pushed to the machine **inside this request** and read back from within the account's
    own CageFS view, so a `200` is a statement about the customer's interpreter rather than about our
    database. A `422` means the box did not agree and nothing has been left half-applied.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpHardeningUpdate): Turn runtime hardening on or off for one site. Example:
            {'enabled': False, 'reason': "the client's upload plugin moves a .php template into
            place"}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpHardening
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
