from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_update_policy import SiteWordPressUpdatePolicy
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/update-policy".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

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
) -> Response[Error | SiteWordPressUpdatePolicy]:
    """What this site is set to update by itself, and where it has drifted.

     Returns three things that must never be collapsed into one: the **policy** an operator stored, what
    the site is **actually** configured to do, and the **drift** between them.

    ⛔ A screen showing only the stored policy cannot tell a customer that the policy was never applied —
    which is the whole point. A decision is applied when a row changes, and the row that decides whether
    a WordPress updates itself lives on that WordPress, not in this platform's database. A customer can
    change any of it from wp-admin, a plugin can change it on activation, and a restored backup carries
    the old settings back.

    ⛔ `observed_core` is `""` when `WP_AUTO_UPDATE_CORE` is **not defined at all**, which is NOT the
    same as `off` — an undefined constant means WordPress applies its own default, which is `minor`.
    Rendering the first as the second would tell an operator their sites are not taking security
    releases when in fact they are.

    ⛔ `observed_read` is `false` when the site could not be read (a managed hosting package, or a box
    that did not answer). An empty `drift` is only meaningful while it is `true`; otherwise an
    unreachable site renders as compliant, which is the worst default for a security setting.

    Ungated read — requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpdatePolicy]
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
) -> Error | SiteWordPressUpdatePolicy | None:
    """What this site is set to update by itself, and where it has drifted.

     Returns three things that must never be collapsed into one: the **policy** an operator stored, what
    the site is **actually** configured to do, and the **drift** between them.

    ⛔ A screen showing only the stored policy cannot tell a customer that the policy was never applied —
    which is the whole point. A decision is applied when a row changes, and the row that decides whether
    a WordPress updates itself lives on that WordPress, not in this platform's database. A customer can
    change any of it from wp-admin, a plugin can change it on activation, and a restored backup carries
    the old settings back.

    ⛔ `observed_core` is `""` when `WP_AUTO_UPDATE_CORE` is **not defined at all**, which is NOT the
    same as `off` — an undefined constant means WordPress applies its own default, which is `minor`.
    Rendering the first as the second would tell an operator their sites are not taking security
    releases when in fact they are.

    ⛔ `observed_read` is `false` when the site could not be read (a managed hosting package, or a box
    that did not answer). An empty `drift` is only meaningful while it is `true`; otherwise an
    unreachable site renders as compliant, which is the worst default for a security setting.

    Ungated read — requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpdatePolicy
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressUpdatePolicy]:
    """What this site is set to update by itself, and where it has drifted.

     Returns three things that must never be collapsed into one: the **policy** an operator stored, what
    the site is **actually** configured to do, and the **drift** between them.

    ⛔ A screen showing only the stored policy cannot tell a customer that the policy was never applied —
    which is the whole point. A decision is applied when a row changes, and the row that decides whether
    a WordPress updates itself lives on that WordPress, not in this platform's database. A customer can
    change any of it from wp-admin, a plugin can change it on activation, and a restored backup carries
    the old settings back.

    ⛔ `observed_core` is `""` when `WP_AUTO_UPDATE_CORE` is **not defined at all**, which is NOT the
    same as `off` — an undefined constant means WordPress applies its own default, which is `minor`.
    Rendering the first as the second would tell an operator their sites are not taking security
    releases when in fact they are.

    ⛔ `observed_read` is `false` when the site could not be read (a managed hosting package, or a box
    that did not answer). An empty `drift` is only meaningful while it is `true`; otherwise an
    unreachable site renders as compliant, which is the worst default for a security setting.

    Ungated read — requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpdatePolicy]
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
) -> Error | SiteWordPressUpdatePolicy | None:
    """What this site is set to update by itself, and where it has drifted.

     Returns three things that must never be collapsed into one: the **policy** an operator stored, what
    the site is **actually** configured to do, and the **drift** between them.

    ⛔ A screen showing only the stored policy cannot tell a customer that the policy was never applied —
    which is the whole point. A decision is applied when a row changes, and the row that decides whether
    a WordPress updates itself lives on that WordPress, not in this platform's database. A customer can
    change any of it from wp-admin, a plugin can change it on activation, and a restored backup carries
    the old settings back.

    ⛔ `observed_core` is `""` when `WP_AUTO_UPDATE_CORE` is **not defined at all**, which is NOT the
    same as `off` — an undefined constant means WordPress applies its own default, which is `minor`.
    Rendering the first as the second would tell an operator their sites are not taking security
    releases when in fact they are.

    ⛔ `observed_read` is `false` when the site could not be read (a managed hosting package, or a box
    that did not answer). An empty `drift` is only meaningful while it is `true`; otherwise an
    unreachable site renders as compliant, which is the worst default for a security setting.

    Ungated read — requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
        )
    ).parsed
