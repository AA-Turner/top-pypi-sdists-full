from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.application_password import ApplicationPassword
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/application-access/reset-password".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApplicationPassword | Error | None:
    if response.status_code == 200:
        response_200 = ApplicationPassword.from_dict(response.json())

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
) -> Response[ApplicationPassword | Error]:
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
) -> Response[ApplicationPassword | Error]:
    """Reset the administrator password of the application installed on a site.

     Sets a new administrator password on the site's application and returns it once (`no-store`).
    Offered where `can_reset_password` on `getSiteApplicationAccess` is true (Joomla, Drupal, Magento,
    PrestaShop and Nextcloud today). The new password is the site's derived administrator password at
    the next rotation epoch, so it is **never stored**, and `revealSiteApplicationPassword` shows it
    again afterwards. It is set on the server by the application's own password routine and checked
    there by its own verifier before the epoch moves, so the panel never shows a password the site
    refuses. A reset replaces a password the customer set themselves: `is_custom` becomes false. The
    administrator is the one `getSiteApplicationAccess` names as `username`. Requires `sites.view` and
    `sites.panel_access` in the site's organisation. Each reset is audit-logged as
    `site.application_password_reset` with the real actor (the password is never in it). Refusals carry
    a `code` in `details[].code` (field `site`): `APP_PASSWORD_RESET_UNSUPPORTED` (409),
    `SITE_NOT_SERVING` (409), `ADMIN_NOT_FOUND` (409, no administrator of that name on the site, for
    example it was renamed), `PLATFORM_CANNOT_RESET` (422), `PASSWORD_UNAVAILABLE` or `RESET_FAILED`
    (503, the reset never reached the server; the old password still works), `RESET_UNCONFIRMED` (503,
    the reset reached the server and no confirmed answer came back, so the site may have the new
    password; retrying sets the same password); none of them writes an audit row.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationPassword | Error]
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
) -> ApplicationPassword | Error | None:
    """Reset the administrator password of the application installed on a site.

     Sets a new administrator password on the site's application and returns it once (`no-store`).
    Offered where `can_reset_password` on `getSiteApplicationAccess` is true (Joomla, Drupal, Magento,
    PrestaShop and Nextcloud today). The new password is the site's derived administrator password at
    the next rotation epoch, so it is **never stored**, and `revealSiteApplicationPassword` shows it
    again afterwards. It is set on the server by the application's own password routine and checked
    there by its own verifier before the epoch moves, so the panel never shows a password the site
    refuses. A reset replaces a password the customer set themselves: `is_custom` becomes false. The
    administrator is the one `getSiteApplicationAccess` names as `username`. Requires `sites.view` and
    `sites.panel_access` in the site's organisation. Each reset is audit-logged as
    `site.application_password_reset` with the real actor (the password is never in it). Refusals carry
    a `code` in `details[].code` (field `site`): `APP_PASSWORD_RESET_UNSUPPORTED` (409),
    `SITE_NOT_SERVING` (409), `ADMIN_NOT_FOUND` (409, no administrator of that name on the site, for
    example it was renamed), `PLATFORM_CANNOT_RESET` (422), `PASSWORD_UNAVAILABLE` or `RESET_FAILED`
    (503, the reset never reached the server; the old password still works), `RESET_UNCONFIRMED` (503,
    the reset reached the server and no confirmed answer came back, so the site may have the new
    password; retrying sets the same password); none of them writes an audit row.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationPassword | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApplicationPassword | Error]:
    """Reset the administrator password of the application installed on a site.

     Sets a new administrator password on the site's application and returns it once (`no-store`).
    Offered where `can_reset_password` on `getSiteApplicationAccess` is true (Joomla, Drupal, Magento,
    PrestaShop and Nextcloud today). The new password is the site's derived administrator password at
    the next rotation epoch, so it is **never stored**, and `revealSiteApplicationPassword` shows it
    again afterwards. It is set on the server by the application's own password routine and checked
    there by its own verifier before the epoch moves, so the panel never shows a password the site
    refuses. A reset replaces a password the customer set themselves: `is_custom` becomes false. The
    administrator is the one `getSiteApplicationAccess` names as `username`. Requires `sites.view` and
    `sites.panel_access` in the site's organisation. Each reset is audit-logged as
    `site.application_password_reset` with the real actor (the password is never in it). Refusals carry
    a `code` in `details[].code` (field `site`): `APP_PASSWORD_RESET_UNSUPPORTED` (409),
    `SITE_NOT_SERVING` (409), `ADMIN_NOT_FOUND` (409, no administrator of that name on the site, for
    example it was renamed), `PLATFORM_CANNOT_RESET` (422), `PASSWORD_UNAVAILABLE` or `RESET_FAILED`
    (503, the reset never reached the server; the old password still works), `RESET_UNCONFIRMED` (503,
    the reset reached the server and no confirmed answer came back, so the site may have the new
    password; retrying sets the same password); none of them writes an audit row.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationPassword | Error]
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
) -> ApplicationPassword | Error | None:
    """Reset the administrator password of the application installed on a site.

     Sets a new administrator password on the site's application and returns it once (`no-store`).
    Offered where `can_reset_password` on `getSiteApplicationAccess` is true (Joomla, Drupal, Magento,
    PrestaShop and Nextcloud today). The new password is the site's derived administrator password at
    the next rotation epoch, so it is **never stored**, and `revealSiteApplicationPassword` shows it
    again afterwards. It is set on the server by the application's own password routine and checked
    there by its own verifier before the epoch moves, so the panel never shows a password the site
    refuses. A reset replaces a password the customer set themselves: `is_custom` becomes false. The
    administrator is the one `getSiteApplicationAccess` names as `username`. Requires `sites.view` and
    `sites.panel_access` in the site's organisation. Each reset is audit-logged as
    `site.application_password_reset` with the real actor (the password is never in it). Refusals carry
    a `code` in `details[].code` (field `site`): `APP_PASSWORD_RESET_UNSUPPORTED` (409),
    `SITE_NOT_SERVING` (409), `ADMIN_NOT_FOUND` (409, no administrator of that name on the site, for
    example it was renamed), `PLATFORM_CANNOT_RESET` (422), `PASSWORD_UNAVAILABLE` or `RESET_FAILED`
    (503, the reset never reached the server; the old password still works), `RESET_UNCONFIRMED` (503,
    the reset reached the server and no confirmed answer came back, so the site may have the new
    password; retrying sets the same password); none of them writes an audit row.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationPassword | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
