from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_site_turnstile_action import ActOnSiteTurnstileAction
from ...models.error import Error
from ...models.site_turnstile import SiteTurnstile
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    action: ActOnSiteTurnstileAction,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/turnstile/{action}".format(
            site_id=quote(str(site_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteTurnstile | None:
    if response.status_code == 200:
        response_200 = SiteTurnstile.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = SiteTurnstile.from_dict(response.json())

        return response_202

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTurnstile]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    action: ActOnSiteTurnstileAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTurnstile]:
    """Put the Turnstile login check on a site, take it off, or read it back (staff, audit-logged).

     `enable` asks for the check on the site and `disable` for it off; both answer `202` and run as the
    same background job the customer's switch starts (Q335): `enable` creates the site's widget in a
    pool account with room (if it has none), installs the check on the site and reads it back; `disable`
    removes it from the site and deletes the widget and its secret. Poll the `GET` while `busy`. `409`
    while a change is still running, or for a site that cannot carry the check. `check` reads the site
    back without changing it and answers `200` (`409` when the site could not be read). Requires staff +
    `fleet.manage`.

    Args:
        site_id (UUID):
        action (ActOnSiteTurnstileAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTurnstile]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        action=action,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    action: ActOnSiteTurnstileAction,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTurnstile | None:
    """Put the Turnstile login check on a site, take it off, or read it back (staff, audit-logged).

     `enable` asks for the check on the site and `disable` for it off; both answer `202` and run as the
    same background job the customer's switch starts (Q335): `enable` creates the site's widget in a
    pool account with room (if it has none), installs the check on the site and reads it back; `disable`
    removes it from the site and deletes the widget and its secret. Poll the `GET` while `busy`. `409`
    while a change is still running, or for a site that cannot carry the check. `check` reads the site
    back without changing it and answers `200` (`409` when the site could not be read). Requires staff +
    `fleet.manage`.

    Args:
        site_id (UUID):
        action (ActOnSiteTurnstileAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTurnstile
    """

    return sync_detailed(
        site_id=site_id,
        action=action,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    action: ActOnSiteTurnstileAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTurnstile]:
    """Put the Turnstile login check on a site, take it off, or read it back (staff, audit-logged).

     `enable` asks for the check on the site and `disable` for it off; both answer `202` and run as the
    same background job the customer's switch starts (Q335): `enable` creates the site's widget in a
    pool account with room (if it has none), installs the check on the site and reads it back; `disable`
    removes it from the site and deletes the widget and its secret. Poll the `GET` while `busy`. `409`
    while a change is still running, or for a site that cannot carry the check. `check` reads the site
    back without changing it and answers `200` (`409` when the site could not be read). Requires staff +
    `fleet.manage`.

    Args:
        site_id (UUID):
        action (ActOnSiteTurnstileAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTurnstile]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        action=action,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    action: ActOnSiteTurnstileAction,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTurnstile | None:
    """Put the Turnstile login check on a site, take it off, or read it back (staff, audit-logged).

     `enable` asks for the check on the site and `disable` for it off; both answer `202` and run as the
    same background job the customer's switch starts (Q335): `enable` creates the site's widget in a
    pool account with room (if it has none), installs the check on the site and reads it back; `disable`
    removes it from the site and deletes the widget and its secret. Poll the `GET` while `busy`. `409`
    while a change is still running, or for a site that cannot carry the check. `check` reads the site
    back without changing it and answers `200` (`409` when the site could not be read). Requires staff +
    `fleet.manage`.

    Args:
        site_id (UUID):
        action (ActOnSiteTurnstileAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTurnstile
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            action=action,
            client=client,
        )
    ).parsed
