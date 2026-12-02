from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_word_press_user_role_body import SetSiteWordPressUserRoleBody
from ...models.site_word_press_user import SiteWordPressUser
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    wp_user_id: str,
    *,
    body: SetSiteWordPressUserRoleBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/wordpress/users/{wp_user_id}/role".format(
            site_id=quote(str(site_id), safe=""),
            wp_user_id=quote(str(wp_user_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressUser | None:
    if response.status_code == 200:
        response_200 = SiteWordPressUser.from_dict(response.json())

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
) -> Response[Error | SiteWordPressUser]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    wp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteWordPressUserRoleBody,
) -> Response[Error | SiteWordPressUser]:
    """Change a WordPress account's role.

     Replaces the account's roles with exactly the one in the body — the other half of "add and remove
    administrators", and the half that lets a customer fix a mistake without deleting somebody's account
    and their authorship along with it.

    ⛔ **Replaces, never adds.** WordPress lets one account hold several roles at once, so granting the
    new role without removing the old one would leave a "demoted" administrator holding both — an
    account that reads as an editor on every screen and can still do everything. That outcome is
    indistinguishable from a successful demotion, which is why the distinction is stated here rather
    than left to the implementation.

    Its own path rather than a field on the user resource, for the same reason the password reset has
    one: a role change and a delete must not be two shapes of one request.

    **Promoting to `administrator` and demoting *from* one both** require the package's administrator-
    management capability, not merely `wp_users`. The promotion is obvious; the demotion matters just as
    much, because removing the last administrator's role locks every human out of the site as thoroughly
    as deleting them would. `422` for a role the install does not define, or a platform with no role
    field. `404` for a site with no vendor hosting package, and for an id that is not on it. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_user_id (str):
        body (SetSiteWordPressUserRoleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUser]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        wp_user_id=wp_user_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    wp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteWordPressUserRoleBody,
) -> Error | SiteWordPressUser | None:
    """Change a WordPress account's role.

     Replaces the account's roles with exactly the one in the body — the other half of "add and remove
    administrators", and the half that lets a customer fix a mistake without deleting somebody's account
    and their authorship along with it.

    ⛔ **Replaces, never adds.** WordPress lets one account hold several roles at once, so granting the
    new role without removing the old one would leave a "demoted" administrator holding both — an
    account that reads as an editor on every screen and can still do everything. That outcome is
    indistinguishable from a successful demotion, which is why the distinction is stated here rather
    than left to the implementation.

    Its own path rather than a field on the user resource, for the same reason the password reset has
    one: a role change and a delete must not be two shapes of one request.

    **Promoting to `administrator` and demoting *from* one both** require the package's administrator-
    management capability, not merely `wp_users`. The promotion is obvious; the demotion matters just as
    much, because removing the last administrator's role locks every human out of the site as thoroughly
    as deleting them would. `422` for a role the install does not define, or a platform with no role
    field. `404` for a site with no vendor hosting package, and for an id that is not on it. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_user_id (str):
        body (SetSiteWordPressUserRoleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUser
    """

    return sync_detailed(
        site_id=site_id,
        wp_user_id=wp_user_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    wp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteWordPressUserRoleBody,
) -> Response[Error | SiteWordPressUser]:
    """Change a WordPress account's role.

     Replaces the account's roles with exactly the one in the body — the other half of "add and remove
    administrators", and the half that lets a customer fix a mistake without deleting somebody's account
    and their authorship along with it.

    ⛔ **Replaces, never adds.** WordPress lets one account hold several roles at once, so granting the
    new role without removing the old one would leave a "demoted" administrator holding both — an
    account that reads as an editor on every screen and can still do everything. That outcome is
    indistinguishable from a successful demotion, which is why the distinction is stated here rather
    than left to the implementation.

    Its own path rather than a field on the user resource, for the same reason the password reset has
    one: a role change and a delete must not be two shapes of one request.

    **Promoting to `administrator` and demoting *from* one both** require the package's administrator-
    management capability, not merely `wp_users`. The promotion is obvious; the demotion matters just as
    much, because removing the last administrator's role locks every human out of the site as thoroughly
    as deleting them would. `422` for a role the install does not define, or a platform with no role
    field. `404` for a site with no vendor hosting package, and for an id that is not on it. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_user_id (str):
        body (SetSiteWordPressUserRoleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUser]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        wp_user_id=wp_user_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    wp_user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteWordPressUserRoleBody,
) -> Error | SiteWordPressUser | None:
    """Change a WordPress account's role.

     Replaces the account's roles with exactly the one in the body — the other half of "add and remove
    administrators", and the half that lets a customer fix a mistake without deleting somebody's account
    and their authorship along with it.

    ⛔ **Replaces, never adds.** WordPress lets one account hold several roles at once, so granting the
    new role without removing the old one would leave a "demoted" administrator holding both — an
    account that reads as an editor on every screen and can still do everything. That outcome is
    indistinguishable from a successful demotion, which is why the distinction is stated here rather
    than left to the implementation.

    Its own path rather than a field on the user resource, for the same reason the password reset has
    one: a role change and a delete must not be two shapes of one request.

    **Promoting to `administrator` and demoting *from* one both** require the package's administrator-
    management capability, not merely `wp_users`. The promotion is obvious; the demotion matters just as
    much, because removing the last administrator's role locks every human out of the site as thoroughly
    as deleting them would. `422` for a role the install does not define, or a platform with no role
    field. `404` for a site with no vendor hosting package, and for an id that is not on it. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_user_id (str):
        body (SetSiteWordPressUserRoleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUser
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            wp_user_id=wp_user_id,
            client=client,
            body=body,
        )
    ).parsed
