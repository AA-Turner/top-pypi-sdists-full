from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_word_press_update_policy_body import SetSiteWordPressUpdatePolicyBody
from ...models.site_word_press_update_policy import SiteWordPressUpdatePolicy
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SetSiteWordPressUpdatePolicyBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/wordpress/update-policy".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressUpdatePolicy | None:
    if response.status_code == 200:
        response_200 = SiteWordPressUpdatePolicy.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteWordPressUpdatePolicy]:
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
    body: SetSiteWordPressUpdatePolicyBody,
) -> Response[Error | SiteWordPressUpdatePolicy]:
    """Set the site's auto-update policy and apply it to WordPress.

     Stores the policy **and writes it to the site in the same call**, then re-reads the site and returns
    what it found.

    ⛔ Storing without applying is the defect this endpoint exists to avoid: a stored row saying `core:
    off` over a WordPress that is still updating itself is worse than no row, because the screen then
    says the operator's decision took effect. The response body is a fresh read, never an echo of the
    request.

    ⛔ On a failed apply the policy row keeps `apply_error` **and** the call answers `422`. Only
    recording it would be a silent failure; only raising it would leave a stored policy nobody knows was
    never applied.

    `ring` is the **staged-rollout** ring this site belongs to — `canary`, `early` or `general`. It is a
    property of the site, not of the change, so an operator picks their canaries once and every later
    rollout inherits the choice.

    ⛔ **Fleet only** — refused where `wp_update_policy` is `false`, because it is written with `wp
    config set` and `wp plugin auto-updates` and this platform publishes no equivalent. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressUpdatePolicyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpdatePolicy]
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
    body: SetSiteWordPressUpdatePolicyBody,
) -> Error | SiteWordPressUpdatePolicy | None:
    """Set the site's auto-update policy and apply it to WordPress.

     Stores the policy **and writes it to the site in the same call**, then re-reads the site and returns
    what it found.

    ⛔ Storing without applying is the defect this endpoint exists to avoid: a stored row saying `core:
    off` over a WordPress that is still updating itself is worse than no row, because the screen then
    says the operator's decision took effect. The response body is a fresh read, never an echo of the
    request.

    ⛔ On a failed apply the policy row keeps `apply_error` **and** the call answers `422`. Only
    recording it would be a silent failure; only raising it would leave a stored policy nobody knows was
    never applied.

    `ring` is the **staged-rollout** ring this site belongs to — `canary`, `early` or `general`. It is a
    property of the site, not of the change, so an operator picks their canaries once and every later
    rollout inherits the choice.

    ⛔ **Fleet only** — refused where `wp_update_policy` is `false`, because it is written with `wp
    config set` and `wp plugin auto-updates` and this platform publishes no equivalent. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressUpdatePolicyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpdatePolicy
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
    body: SetSiteWordPressUpdatePolicyBody,
) -> Response[Error | SiteWordPressUpdatePolicy]:
    """Set the site's auto-update policy and apply it to WordPress.

     Stores the policy **and writes it to the site in the same call**, then re-reads the site and returns
    what it found.

    ⛔ Storing without applying is the defect this endpoint exists to avoid: a stored row saying `core:
    off` over a WordPress that is still updating itself is worse than no row, because the screen then
    says the operator's decision took effect. The response body is a fresh read, never an echo of the
    request.

    ⛔ On a failed apply the policy row keeps `apply_error` **and** the call answers `422`. Only
    recording it would be a silent failure; only raising it would leave a stored policy nobody knows was
    never applied.

    `ring` is the **staged-rollout** ring this site belongs to — `canary`, `early` or `general`. It is a
    property of the site, not of the change, so an operator picks their canaries once and every later
    rollout inherits the choice.

    ⛔ **Fleet only** — refused where `wp_update_policy` is `false`, because it is written with `wp
    config set` and `wp plugin auto-updates` and this platform publishes no equivalent. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressUpdatePolicyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpdatePolicy]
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
    body: SetSiteWordPressUpdatePolicyBody,
) -> Error | SiteWordPressUpdatePolicy | None:
    """Set the site's auto-update policy and apply it to WordPress.

     Stores the policy **and writes it to the site in the same call**, then re-reads the site and returns
    what it found.

    ⛔ Storing without applying is the defect this endpoint exists to avoid: a stored row saying `core:
    off` over a WordPress that is still updating itself is worse than no row, because the screen then
    says the operator's decision took effect. The response body is a fresh read, never an echo of the
    request.

    ⛔ On a failed apply the policy row keeps `apply_error` **and** the call answers `422`. Only
    recording it would be a silent failure; only raising it would leave a stored policy nobody knows was
    never applied.

    `ring` is the **staged-rollout** ring this site belongs to — `canary`, `early` or `general`. It is a
    property of the site, not of the change, so an operator picks their canaries once and every later
    rollout inherits the choice.

    ⛔ **Fleet only** — refused where `wp_update_policy` is `false`, because it is written with `wp
    config set` and `wp plugin auto-updates` and this platform publishes no equivalent. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressUpdatePolicyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpdatePolicy
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
