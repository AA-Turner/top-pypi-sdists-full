from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_tld_pricing_page import AdminTldPricingPage
from ...models.error import Error
from ...models.tld_category import TldCategory
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
    category: TldCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    json_category: str | Unset = UNSET
    if not isinstance(category, Unset):
        json_category = category.value

    params["category"] = json_category

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/domains/tld-pricing",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTldPricingPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminTldPricingPage.from_dict(response.json())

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
) -> Response[AdminTldPricingPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    category: TldCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminTldPricingPage | Error]:
    """The TLD catalogue with cost, margin and realised trade (staff).

     The staff margin screen (issue #481). It answers *"where are the prices we set for them compared to
    what we get charged"*, which was unanswerable — **not** because the data was missing (`TldPrice` has
    carried cost, sell and margin since the catalogue landed) but because nothing read it. A margin
    ledger with no reader is a ledger that does not exist.

    **Staff only, and deliberately a separate path from `/v1/domains/tld-pricing`.** The registrar
    wholesale is an engine secret (CLAUDE.md §2.4); the surest way to keep it off the customer table is
    for the customer table to be served by code that cannot reach it. Requires `plans.view` **granted
    through a staff org** — the permission alone is not enough, because ordinary customer roles carry
    it.

    Reported in the authored currency (USD), not the caller's: a margin is a property of the price we
    set, and re-expressing it through a live FX rate would make yesterday's margin move because a rate
    did. `minor_exponent` states the ISO-4217 exponent the integers are in, so a console never falls
    back to CLDR's display digits — they disagree for HUF/RSD/ALL and print a 100x price.

    **Cursor-paginated and searched server-side (issue #569).** The first version returned the entire
    catalogue in one body and the console filtered it in JavaScript. That is fine at fifteen TLDs and
    unusable at the ~1,500 the registrar catalogue sync imports — ~7,500 operation rows in one response.
    `q` is a substring match on the TLD label, applied by the server; a client-side filter over a paged
    response searches only the page in hand.

    **Inactive TLDs are included.** The sync deliberately imports an extension it cannot fully price as
    inactive, and this is the screen on which someone prices it.

    `summary` is present on the **first page only** and describes the whole catalogue, not the page: it
    is what keeps the KPI tiles from being arithmetic over fifty rows rendered as a fact about 1,500.

    Args:
        q (str | Unset):
        category (TldCategory | Unset): The registry family a TLD belongs to. Its job is **bulk
            pricing** (a markup per family, overridden per TLD); it is also the axis the staff
            catalogue groups by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per
            name, and modelling that twice would make a row that contradicts itself expressible.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTldPricingPage | Error]
    """

    kwargs = _get_kwargs(
        q=q,
        category=category,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    category: TldCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminTldPricingPage | Error | None:
    """The TLD catalogue with cost, margin and realised trade (staff).

     The staff margin screen (issue #481). It answers *"where are the prices we set for them compared to
    what we get charged"*, which was unanswerable — **not** because the data was missing (`TldPrice` has
    carried cost, sell and margin since the catalogue landed) but because nothing read it. A margin
    ledger with no reader is a ledger that does not exist.

    **Staff only, and deliberately a separate path from `/v1/domains/tld-pricing`.** The registrar
    wholesale is an engine secret (CLAUDE.md §2.4); the surest way to keep it off the customer table is
    for the customer table to be served by code that cannot reach it. Requires `plans.view` **granted
    through a staff org** — the permission alone is not enough, because ordinary customer roles carry
    it.

    Reported in the authored currency (USD), not the caller's: a margin is a property of the price we
    set, and re-expressing it through a live FX rate would make yesterday's margin move because a rate
    did. `minor_exponent` states the ISO-4217 exponent the integers are in, so a console never falls
    back to CLDR's display digits — they disagree for HUF/RSD/ALL and print a 100x price.

    **Cursor-paginated and searched server-side (issue #569).** The first version returned the entire
    catalogue in one body and the console filtered it in JavaScript. That is fine at fifteen TLDs and
    unusable at the ~1,500 the registrar catalogue sync imports — ~7,500 operation rows in one response.
    `q` is a substring match on the TLD label, applied by the server; a client-side filter over a paged
    response searches only the page in hand.

    **Inactive TLDs are included.** The sync deliberately imports an extension it cannot fully price as
    inactive, and this is the screen on which someone prices it.

    `summary` is present on the **first page only** and describes the whole catalogue, not the page: it
    is what keeps the KPI tiles from being arithmetic over fifty rows rendered as a fact about 1,500.

    Args:
        q (str | Unset):
        category (TldCategory | Unset): The registry family a TLD belongs to. Its job is **bulk
            pricing** (a markup per family, overridden per TLD); it is also the axis the staff
            catalogue groups by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per
            name, and modelling that twice would make a row that contradicts itself expressible.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTldPricingPage | Error
    """

    return sync_detailed(
        client=client,
        q=q,
        category=category,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    category: TldCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminTldPricingPage | Error]:
    """The TLD catalogue with cost, margin and realised trade (staff).

     The staff margin screen (issue #481). It answers *"where are the prices we set for them compared to
    what we get charged"*, which was unanswerable — **not** because the data was missing (`TldPrice` has
    carried cost, sell and margin since the catalogue landed) but because nothing read it. A margin
    ledger with no reader is a ledger that does not exist.

    **Staff only, and deliberately a separate path from `/v1/domains/tld-pricing`.** The registrar
    wholesale is an engine secret (CLAUDE.md §2.4); the surest way to keep it off the customer table is
    for the customer table to be served by code that cannot reach it. Requires `plans.view` **granted
    through a staff org** — the permission alone is not enough, because ordinary customer roles carry
    it.

    Reported in the authored currency (USD), not the caller's: a margin is a property of the price we
    set, and re-expressing it through a live FX rate would make yesterday's margin move because a rate
    did. `minor_exponent` states the ISO-4217 exponent the integers are in, so a console never falls
    back to CLDR's display digits — they disagree for HUF/RSD/ALL and print a 100x price.

    **Cursor-paginated and searched server-side (issue #569).** The first version returned the entire
    catalogue in one body and the console filtered it in JavaScript. That is fine at fifteen TLDs and
    unusable at the ~1,500 the registrar catalogue sync imports — ~7,500 operation rows in one response.
    `q` is a substring match on the TLD label, applied by the server; a client-side filter over a paged
    response searches only the page in hand.

    **Inactive TLDs are included.** The sync deliberately imports an extension it cannot fully price as
    inactive, and this is the screen on which someone prices it.

    `summary` is present on the **first page only** and describes the whole catalogue, not the page: it
    is what keeps the KPI tiles from being arithmetic over fifty rows rendered as a fact about 1,500.

    Args:
        q (str | Unset):
        category (TldCategory | Unset): The registry family a TLD belongs to. Its job is **bulk
            pricing** (a markup per family, overridden per TLD); it is also the axis the staff
            catalogue groups by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per
            name, and modelling that twice would make a row that contradicts itself expressible.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTldPricingPage | Error]
    """

    kwargs = _get_kwargs(
        q=q,
        category=category,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    category: TldCategory | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminTldPricingPage | Error | None:
    """The TLD catalogue with cost, margin and realised trade (staff).

     The staff margin screen (issue #481). It answers *"where are the prices we set for them compared to
    what we get charged"*, which was unanswerable — **not** because the data was missing (`TldPrice` has
    carried cost, sell and margin since the catalogue landed) but because nothing read it. A margin
    ledger with no reader is a ledger that does not exist.

    **Staff only, and deliberately a separate path from `/v1/domains/tld-pricing`.** The registrar
    wholesale is an engine secret (CLAUDE.md §2.4); the surest way to keep it off the customer table is
    for the customer table to be served by code that cannot reach it. Requires `plans.view` **granted
    through a staff org** — the permission alone is not enough, because ordinary customer roles carry
    it.

    Reported in the authored currency (USD), not the caller's: a margin is a property of the price we
    set, and re-expressing it through a live FX rate would make yesterday's margin move because a rate
    did. `minor_exponent` states the ISO-4217 exponent the integers are in, so a console never falls
    back to CLDR's display digits — they disagree for HUF/RSD/ALL and print a 100x price.

    **Cursor-paginated and searched server-side (issue #569).** The first version returned the entire
    catalogue in one body and the console filtered it in JavaScript. That is fine at fifteen TLDs and
    unusable at the ~1,500 the registrar catalogue sync imports — ~7,500 operation rows in one response.
    `q` is a substring match on the TLD label, applied by the server; a client-side filter over a paged
    response searches only the page in hand.

    **Inactive TLDs are included.** The sync deliberately imports an extension it cannot fully price as
    inactive, and this is the screen on which someone prices it.

    `summary` is present on the **first page only** and describes the whole catalogue, not the page: it
    is what keeps the KPI tiles from being arithmetic over fifty rows rendered as a fact about 1,500.

    Args:
        q (str | Unset):
        category (TldCategory | Unset): The registry family a TLD belongs to. Its job is **bulk
            pricing** (a markup per family, overridden per TLD); it is also the axis the staff
            catalogue groups by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per
            name, and modelling that twice would make a row that contradicts itself expressible.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTldPricingPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            category=category,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
