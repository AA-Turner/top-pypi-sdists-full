from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wp_login_grant import WpLoginGrant
from ...models.wp_login_request import WpLoginRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    site_id: UUID,
    *,
    body: WpLoginRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/sites/{site_id}/wp-login".format(
            external_id=quote(str(external_id), safe=""),
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WpLoginGrant | None:
    if response.status_code == 201:
        response_201 = WpLoginGrant.from_dict(response.json())

        return response_201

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
) -> Response[Error | WpLoginGrant]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WpLoginRequest | Unset = UNSET,
) -> Response[Error | WpLoginGrant]:
    """One-click WordPress admin for your customer's site.

     Mints the same short-lived, single-use, site-bound WordPress sign-in as the customer's own
    "WordPress admin" button (`wpLogin`) — same preflight, same token, same audit row
    (`site.wp_login.issued`, recording the partner and `external_id`; the token and URL are never
    audited). Send the customer's browser to `url` at once: the token expires in about two minutes and
    works once. Only for a customer whose organization YOU created (`created_org`); one who linked an
    account they already had is refused `422` `not_delegable`. A site outside the customer's
    organization, or an unknown customer, is `404`. `422` for a site that is not WordPress/WooCommerce,
    `409` for one that is not serving or not reachable, and `409` with `details[].code`
    `move_in_progress` (a move into the site is not `live` yet, so its domain still opens the original
    copy) or `import_in_progress` (an import into it has not finished); `503` when one-click login is
    not configured. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WpLoginGrant]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WpLoginRequest | Unset = UNSET,
) -> Error | WpLoginGrant | None:
    """One-click WordPress admin for your customer's site.

     Mints the same short-lived, single-use, site-bound WordPress sign-in as the customer's own
    "WordPress admin" button (`wpLogin`) — same preflight, same token, same audit row
    (`site.wp_login.issued`, recording the partner and `external_id`; the token and URL are never
    audited). Send the customer's browser to `url` at once: the token expires in about two minutes and
    works once. Only for a customer whose organization YOU created (`created_org`); one who linked an
    account they already had is refused `422` `not_delegable`. A site outside the customer's
    organization, or an unknown customer, is `404`. `422` for a site that is not WordPress/WooCommerce,
    `409` for one that is not serving or not reachable, and `409` with `details[].code`
    `move_in_progress` (a move into the site is not `live` yet, so its domain still opens the original
    copy) or `import_in_progress` (an import into it has not finished); `503` when one-click login is
    not configured. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WpLoginGrant
    """

    return sync_detailed(
        external_id=external_id,
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WpLoginRequest | Unset = UNSET,
) -> Response[Error | WpLoginGrant]:
    """One-click WordPress admin for your customer's site.

     Mints the same short-lived, single-use, site-bound WordPress sign-in as the customer's own
    "WordPress admin" button (`wpLogin`) — same preflight, same token, same audit row
    (`site.wp_login.issued`, recording the partner and `external_id`; the token and URL are never
    audited). Send the customer's browser to `url` at once: the token expires in about two minutes and
    works once. Only for a customer whose organization YOU created (`created_org`); one who linked an
    account they already had is refused `422` `not_delegable`. A site outside the customer's
    organization, or an unknown customer, is `404`. `422` for a site that is not WordPress/WooCommerce,
    `409` for one that is not serving or not reachable, and `409` with `details[].code`
    `move_in_progress` (a move into the site is not `live` yet, so its domain still opens the original
    copy) or `import_in_progress` (an import into it has not finished); `503` when one-click login is
    not configured. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WpLoginGrant]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WpLoginRequest | Unset = UNSET,
) -> Error | WpLoginGrant | None:
    """One-click WordPress admin for your customer's site.

     Mints the same short-lived, single-use, site-bound WordPress sign-in as the customer's own
    "WordPress admin" button (`wpLogin`) — same preflight, same token, same audit row
    (`site.wp_login.issued`, recording the partner and `external_id`; the token and URL are never
    audited). Send the customer's browser to `url` at once: the token expires in about two minutes and
    works once. Only for a customer whose organization YOU created (`created_org`); one who linked an
    account they already had is refused `422` `not_delegable`. A site outside the customer's
    organization, or an unknown customer, is `404`. `422` for a site that is not WordPress/WooCommerce,
    `409` for one that is not serving or not reachable, and `409` with `details[].code`
    `move_in_progress` (a move into the site is not `live` yet, so its domain still opens the original
    copy) or `import_in_progress` (an import into it has not finished); `503` when one-click login is
    not configured. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WpLoginGrant
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
