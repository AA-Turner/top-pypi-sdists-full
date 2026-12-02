from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tld_category import TldCategory
from ...models.tld_category_margin_result import TldCategoryMarginResult
from ...models.tld_category_margin_update import TldCategoryMarginUpdate
from ...types import Response


def _get_kwargs(
    category: TldCategory,
    *,
    body: TldCategoryMarginUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/domains/tld-categories/{category}".format(
            category=quote(str(category), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TldCategoryMarginResult | None:
    if response.status_code == 200:
        response_200 = TldCategoryMarginResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | TldCategoryMarginResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    category: TldCategory,
    *,
    client: AuthenticatedClient | Client,
    body: TldCategoryMarginUpdate,
) -> Response[Error | TldCategoryMarginResult]:
    """Set the default markup for a whole TLD category (staff).

     The bulk pricing knob, and the reason it exists is arithmetic: nobody sets a margin on 1,500
    extensions one row at a time, so a markup that can only be expressed per TLD is a markup that never
    gets set. Requires `plans.edit` through a staff org and is audit-logged in the same transaction as
    the change (§2.4).

    Resolution order for any given price row is `sell_override_minor` → `margin_bps_override` → **this**
    → the platform default. A TLD carrying its own override is untouched by a category sweep, so a bulk
    edit can never silently discard an individual decision.

    `margin_bps: null` deletes the category rule and returns its extensions to the platform default. The
    write **re-prices every row it governs synchronously** — a margin that waited for the nightly sync
    would leave the owner looking at unchanged prices with no way to tell whether the save worked.
    `rows_repriced` is what actually moved, which can legitimately be `0` when every TLD in the category
    carries its own override.

    Args:
        category (TldCategory): The registry family a TLD belongs to. Its job is **bulk pricing**
            (a markup per family, overridden per TLD); it is also the axis the staff catalogue groups
            by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per
            name, and modelling that twice would make a row that contradicts itself expressible.
        body (TldCategoryMarginUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TldCategoryMarginResult]
    """

    kwargs = _get_kwargs(
        category=category,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    category: TldCategory,
    *,
    client: AuthenticatedClient | Client,
    body: TldCategoryMarginUpdate,
) -> Error | TldCategoryMarginResult | None:
    """Set the default markup for a whole TLD category (staff).

     The bulk pricing knob, and the reason it exists is arithmetic: nobody sets a margin on 1,500
    extensions one row at a time, so a markup that can only be expressed per TLD is a markup that never
    gets set. Requires `plans.edit` through a staff org and is audit-logged in the same transaction as
    the change (§2.4).

    Resolution order for any given price row is `sell_override_minor` → `margin_bps_override` → **this**
    → the platform default. A TLD carrying its own override is untouched by a category sweep, so a bulk
    edit can never silently discard an individual decision.

    `margin_bps: null` deletes the category rule and returns its extensions to the platform default. The
    write **re-prices every row it governs synchronously** — a margin that waited for the nightly sync
    would leave the owner looking at unchanged prices with no way to tell whether the save worked.
    `rows_repriced` is what actually moved, which can legitimately be `0` when every TLD in the category
    carries its own override.

    Args:
        category (TldCategory): The registry family a TLD belongs to. Its job is **bulk pricing**
            (a markup per family, overridden per TLD); it is also the axis the staff catalogue groups
            by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per
            name, and modelling that twice would make a row that contradicts itself expressible.
        body (TldCategoryMarginUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TldCategoryMarginResult
    """

    return sync_detailed(
        category=category,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    category: TldCategory,
    *,
    client: AuthenticatedClient | Client,
    body: TldCategoryMarginUpdate,
) -> Response[Error | TldCategoryMarginResult]:
    """Set the default markup for a whole TLD category (staff).

     The bulk pricing knob, and the reason it exists is arithmetic: nobody sets a margin on 1,500
    extensions one row at a time, so a markup that can only be expressed per TLD is a markup that never
    gets set. Requires `plans.edit` through a staff org and is audit-logged in the same transaction as
    the change (§2.4).

    Resolution order for any given price row is `sell_override_minor` → `margin_bps_override` → **this**
    → the platform default. A TLD carrying its own override is untouched by a category sweep, so a bulk
    edit can never silently discard an individual decision.

    `margin_bps: null` deletes the category rule and returns its extensions to the platform default. The
    write **re-prices every row it governs synchronously** — a margin that waited for the nightly sync
    would leave the owner looking at unchanged prices with no way to tell whether the save worked.
    `rows_repriced` is what actually moved, which can legitimately be `0` when every TLD in the category
    carries its own override.

    Args:
        category (TldCategory): The registry family a TLD belongs to. Its job is **bulk pricing**
            (a markup per family, overridden per TLD); it is also the axis the staff catalogue groups
            by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per
            name, and modelling that twice would make a row that contradicts itself expressible.
        body (TldCategoryMarginUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TldCategoryMarginResult]
    """

    kwargs = _get_kwargs(
        category=category,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    category: TldCategory,
    *,
    client: AuthenticatedClient | Client,
    body: TldCategoryMarginUpdate,
) -> Error | TldCategoryMarginResult | None:
    """Set the default markup for a whole TLD category (staff).

     The bulk pricing knob, and the reason it exists is arithmetic: nobody sets a margin on 1,500
    extensions one row at a time, so a markup that can only be expressed per TLD is a markup that never
    gets set. Requires `plans.edit` through a staff org and is audit-logged in the same transaction as
    the change (§2.4).

    Resolution order for any given price row is `sell_override_minor` → `margin_bps_override` → **this**
    → the platform default. A TLD carrying its own override is untouched by a category sweep, so a bulk
    edit can never silently discard an individual decision.

    `margin_bps: null` deletes the category rule and returns its extensions to the platform default. The
    write **re-prices every row it governs synchronously** — a margin that waited for the nightly sync
    would leave the owner looking at unchanged prices with no way to tell whether the save worked.
    `rows_repriced` is what actually moved, which can legitimately be `0` when every TLD in the category
    carries its own override.

    Args:
        category (TldCategory): The registry family a TLD belongs to. Its job is **bulk pricing**
            (a markup per family, overridden per TLD); it is also the axis the staff catalogue groups
            by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per
            name, and modelling that twice would make a row that contradicts itself expressible.
        body (TldCategoryMarginUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TldCategoryMarginResult
    """

    return (
        await asyncio_detailed(
            category=category,
            client=client,
            body=body,
        )
    ).parsed
