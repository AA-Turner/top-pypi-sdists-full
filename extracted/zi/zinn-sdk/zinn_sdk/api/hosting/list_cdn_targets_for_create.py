from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_cdn_targets_for_create_response_200 import ListCdnTargetsForCreateResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product_line: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/cdn/targets",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListCdnTargetsForCreateResponse200 | None:
    if response.status_code == 200:
        response_200 = ListCdnTargetsForCreateResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListCdnTargetsForCreateResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Response[Error | ListCdnTargetsForCreateResponse200]:
    """Where a NEW site's CDN could be served from.

     The CDN destinations a site you are about to create could be placed on: Zinn®'s own pool, and **one
    row per CDN account you have connected**.

    ⛔⛤ **This exists because the create wizard asked a boolean.** *"Use my own CDN"* is a checkbox, and
    a checkbox cannot name one of two accounts — so a customer with two Cloudflare accounts said
    *"mine"* and the platform chose which. The wizard also showed that checkbox only when a connected
    provider was literally `cloudflare`, so an account on Bunny or CDN77 had no control at all and no
    explanation for its absence.

    ⛔ Pass `product_line`. It is the one input that changes the answer: on a platform-managed line
    (Footprint-Free) every site on one account can be linked to every other on it, which is what that
    line is sold to prevent, so each account comes back choosable with `needs_footprint_ack: true`:
    create the site with `cdn_tier: byo`, the `cdn_account_id` and `footprint_acknowledged: true`
    (create and bulk create refuse it without the acknowledgement). `line_is_platform_managed` is
    retired (P6e-097).

    ⭐ `changes_nameservers` is the field to render before the customer commits. A zone-owning CDN
    assigns nameservers **per account**, so choosing your own account means your registrar must be
    pointed at that account's pair.

    With no CDN account connected, the answer carries one `kind: own` row with `account_id: null` and
    `reason: no_own_account`. The add-site form renders how to bring your own CDN from it (connect your
    own CDN account, or point the site at any other CDN afterwards with a `passthrough` move); owner CDN
    ruling 2026-11-25, DAY-0815.

    Advisory and read-only; the create itself re-checks everything. Requires `sites.create`.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCdnTargetsForCreateResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Error | ListCdnTargetsForCreateResponse200 | None:
    """Where a NEW site's CDN could be served from.

     The CDN destinations a site you are about to create could be placed on: Zinn®'s own pool, and **one
    row per CDN account you have connected**.

    ⛔⛤ **This exists because the create wizard asked a boolean.** *"Use my own CDN"* is a checkbox, and
    a checkbox cannot name one of two accounts — so a customer with two Cloudflare accounts said
    *"mine"* and the platform chose which. The wizard also showed that checkbox only when a connected
    provider was literally `cloudflare`, so an account on Bunny or CDN77 had no control at all and no
    explanation for its absence.

    ⛔ Pass `product_line`. It is the one input that changes the answer: on a platform-managed line
    (Footprint-Free) every site on one account can be linked to every other on it, which is what that
    line is sold to prevent, so each account comes back choosable with `needs_footprint_ack: true`:
    create the site with `cdn_tier: byo`, the `cdn_account_id` and `footprint_acknowledged: true`
    (create and bulk create refuse it without the acknowledgement). `line_is_platform_managed` is
    retired (P6e-097).

    ⭐ `changes_nameservers` is the field to render before the customer commits. A zone-owning CDN
    assigns nameservers **per account**, so choosing your own account means your registrar must be
    pointed at that account's pair.

    With no CDN account connected, the answer carries one `kind: own` row with `account_id: null` and
    `reason: no_own_account`. The add-site form renders how to bring your own CDN from it (connect your
    own CDN account, or point the site at any other CDN afterwards with a `passthrough` move); owner CDN
    ruling 2026-11-25, DAY-0815.

    Advisory and read-only; the create itself re-checks everything. Requires `sites.create`.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCdnTargetsForCreateResponse200
    """

    return sync_detailed(
        client=client,
        product_line=product_line,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Response[Error | ListCdnTargetsForCreateResponse200]:
    """Where a NEW site's CDN could be served from.

     The CDN destinations a site you are about to create could be placed on: Zinn®'s own pool, and **one
    row per CDN account you have connected**.

    ⛔⛤ **This exists because the create wizard asked a boolean.** *"Use my own CDN"* is a checkbox, and
    a checkbox cannot name one of two accounts — so a customer with two Cloudflare accounts said
    *"mine"* and the platform chose which. The wizard also showed that checkbox only when a connected
    provider was literally `cloudflare`, so an account on Bunny or CDN77 had no control at all and no
    explanation for its absence.

    ⛔ Pass `product_line`. It is the one input that changes the answer: on a platform-managed line
    (Footprint-Free) every site on one account can be linked to every other on it, which is what that
    line is sold to prevent, so each account comes back choosable with `needs_footprint_ack: true`:
    create the site with `cdn_tier: byo`, the `cdn_account_id` and `footprint_acknowledged: true`
    (create and bulk create refuse it without the acknowledgement). `line_is_platform_managed` is
    retired (P6e-097).

    ⭐ `changes_nameservers` is the field to render before the customer commits. A zone-owning CDN
    assigns nameservers **per account**, so choosing your own account means your registrar must be
    pointed at that account's pair.

    With no CDN account connected, the answer carries one `kind: own` row with `account_id: null` and
    `reason: no_own_account`. The add-site form renders how to bring your own CDN from it (connect your
    own CDN account, or point the site at any other CDN afterwards with a `passthrough` move); owner CDN
    ruling 2026-11-25, DAY-0815.

    Advisory and read-only; the create itself re-checks everything. Requires `sites.create`.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCdnTargetsForCreateResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Error | ListCdnTargetsForCreateResponse200 | None:
    """Where a NEW site's CDN could be served from.

     The CDN destinations a site you are about to create could be placed on: Zinn®'s own pool, and **one
    row per CDN account you have connected**.

    ⛔⛤ **This exists because the create wizard asked a boolean.** *"Use my own CDN"* is a checkbox, and
    a checkbox cannot name one of two accounts — so a customer with two Cloudflare accounts said
    *"mine"* and the platform chose which. The wizard also showed that checkbox only when a connected
    provider was literally `cloudflare`, so an account on Bunny or CDN77 had no control at all and no
    explanation for its absence.

    ⛔ Pass `product_line`. It is the one input that changes the answer: on a platform-managed line
    (Footprint-Free) every site on one account can be linked to every other on it, which is what that
    line is sold to prevent, so each account comes back choosable with `needs_footprint_ack: true`:
    create the site with `cdn_tier: byo`, the `cdn_account_id` and `footprint_acknowledged: true`
    (create and bulk create refuse it without the acknowledgement). `line_is_platform_managed` is
    retired (P6e-097).

    ⭐ `changes_nameservers` is the field to render before the customer commits. A zone-owning CDN
    assigns nameservers **per account**, so choosing your own account means your registrar must be
    pointed at that account's pair.

    With no CDN account connected, the answer carries one `kind: own` row with `account_id: null` and
    `reason: no_own_account`. The add-site form renders how to bring your own CDN from it (connect your
    own CDN account, or point the site at any other CDN afterwards with a `passthrough` move); owner CDN
    ruling 2026-11-25, DAY-0815.

    Advisory and read-only; the create itself re-checks everything. Requires `sites.create`.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCdnTargetsForCreateResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            product_line=product_line,
        )
    ).parsed
