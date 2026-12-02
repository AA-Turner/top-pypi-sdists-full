from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_approval_queue import MarketplaceApprovalQueue
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    vendor_id: UUID | Unset = UNSET,
    listing_type: str | Unset = UNSET,
    category: str | Unset = UNSET,
    first_submission: bool | Unset = UNSET,
    flagged: bool | Unset = UNSET,
    auto_published: bool | Unset = UNSET,
    min_age_hours: float | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_vendor_id: str | Unset = UNSET
    if not isinstance(vendor_id, Unset):
        json_vendor_id = str(vendor_id)
    params["vendor_id"] = json_vendor_id

    params["listing_type"] = listing_type

    params["category"] = category

    params["first_submission"] = first_submission

    params["flagged"] = flagged

    params["auto_published"] = auto_published

    params["min_age_hours"] = min_age_hours

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/listing-reviews",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceApprovalQueue | None:
    if response.status_code == 200:
        response_200 = MarketplaceApprovalQueue.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceApprovalQueue]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    vendor_id: UUID | Unset = UNSET,
    listing_type: str | Unset = UNSET,
    category: str | Unset = UNSET,
    first_submission: bool | Unset = UNSET,
    flagged: bool | Unset = UNSET,
    auto_published: bool | Unset = UNSET,
    min_age_hours: float | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceApprovalQueue]:
    """The listing approval queue (staff).

     docs/78 §5. Every listing a Zinner® has submitted and no staff member has decided.

    ⚠️ Newest first — keyset pagination over `-id`, which cannot be re-ordered. A reviewer works oldest-
    first through `min_age_hours` and the `summary` block, which counts `pending` and `breaching` over
    the WHOLE queue rather than over the page: a "3 breaching" that meant "3 on this page" would read as
    fixed the moment somebody paged forward.

    Args:
        vendor_id (UUID | Unset):
        listing_type (str | Unset):
        category (str | Unset):
        first_submission (bool | Unset):
        flagged (bool | Unset):
        auto_published (bool | Unset):
        min_age_hours (float | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceApprovalQueue]
    """

    kwargs = _get_kwargs(
        vendor_id=vendor_id,
        listing_type=listing_type,
        category=category,
        first_submission=first_submission,
        flagged=flagged,
        auto_published=auto_published,
        min_age_hours=min_age_hours,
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
    vendor_id: UUID | Unset = UNSET,
    listing_type: str | Unset = UNSET,
    category: str | Unset = UNSET,
    first_submission: bool | Unset = UNSET,
    flagged: bool | Unset = UNSET,
    auto_published: bool | Unset = UNSET,
    min_age_hours: float | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceApprovalQueue | None:
    """The listing approval queue (staff).

     docs/78 §5. Every listing a Zinner® has submitted and no staff member has decided.

    ⚠️ Newest first — keyset pagination over `-id`, which cannot be re-ordered. A reviewer works oldest-
    first through `min_age_hours` and the `summary` block, which counts `pending` and `breaching` over
    the WHOLE queue rather than over the page: a "3 breaching" that meant "3 on this page" would read as
    fixed the moment somebody paged forward.

    Args:
        vendor_id (UUID | Unset):
        listing_type (str | Unset):
        category (str | Unset):
        first_submission (bool | Unset):
        flagged (bool | Unset):
        auto_published (bool | Unset):
        min_age_hours (float | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceApprovalQueue
    """

    return sync_detailed(
        client=client,
        vendor_id=vendor_id,
        listing_type=listing_type,
        category=category,
        first_submission=first_submission,
        flagged=flagged,
        auto_published=auto_published,
        min_age_hours=min_age_hours,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    vendor_id: UUID | Unset = UNSET,
    listing_type: str | Unset = UNSET,
    category: str | Unset = UNSET,
    first_submission: bool | Unset = UNSET,
    flagged: bool | Unset = UNSET,
    auto_published: bool | Unset = UNSET,
    min_age_hours: float | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceApprovalQueue]:
    """The listing approval queue (staff).

     docs/78 §5. Every listing a Zinner® has submitted and no staff member has decided.

    ⚠️ Newest first — keyset pagination over `-id`, which cannot be re-ordered. A reviewer works oldest-
    first through `min_age_hours` and the `summary` block, which counts `pending` and `breaching` over
    the WHOLE queue rather than over the page: a "3 breaching" that meant "3 on this page" would read as
    fixed the moment somebody paged forward.

    Args:
        vendor_id (UUID | Unset):
        listing_type (str | Unset):
        category (str | Unset):
        first_submission (bool | Unset):
        flagged (bool | Unset):
        auto_published (bool | Unset):
        min_age_hours (float | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceApprovalQueue]
    """

    kwargs = _get_kwargs(
        vendor_id=vendor_id,
        listing_type=listing_type,
        category=category,
        first_submission=first_submission,
        flagged=flagged,
        auto_published=auto_published,
        min_age_hours=min_age_hours,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    vendor_id: UUID | Unset = UNSET,
    listing_type: str | Unset = UNSET,
    category: str | Unset = UNSET,
    first_submission: bool | Unset = UNSET,
    flagged: bool | Unset = UNSET,
    auto_published: bool | Unset = UNSET,
    min_age_hours: float | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceApprovalQueue | None:
    """The listing approval queue (staff).

     docs/78 §5. Every listing a Zinner® has submitted and no staff member has decided.

    ⚠️ Newest first — keyset pagination over `-id`, which cannot be re-ordered. A reviewer works oldest-
    first through `min_age_hours` and the `summary` block, which counts `pending` and `breaching` over
    the WHOLE queue rather than over the page: a "3 breaching" that meant "3 on this page" would read as
    fixed the moment somebody paged forward.

    Args:
        vendor_id (UUID | Unset):
        listing_type (str | Unset):
        category (str | Unset):
        first_submission (bool | Unset):
        flagged (bool | Unset):
        auto_published (bool | Unset):
        min_age_hours (float | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceApprovalQueue
    """

    return (
        await asyncio_detailed(
            client=client,
            vendor_id=vendor_id,
            listing_type=listing_type,
            category=category,
            first_submission=first_submission,
            flagged=flagged,
            auto_published=auto_published,
            min_age_hours=min_age_hours,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
