from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.affiliate_sales_page import AffiliateSalesPage
from ...models.error import Error
from ...models.list_affiliate_sales_as import ListAffiliateSalesAs
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 90,
    before: UUID | Unset = UNSET,
    as_: ListAffiliateSalesAs | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["days"] = days

    json_before: str | Unset = UNSET
    if not isinstance(before, Unset):
        json_before = str(before)
    params["before"] = json_before

    json_as_: str | Unset = UNSET
    if not isinstance(as_, Unset):
        json_as_ = as_.value

    params["as"] = json_as_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/affiliate/sales",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AffiliateSalesPage | Error | None:
    if response.status_code == 200:
        response_200 = AffiliateSalesPage.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AffiliateSalesPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 90,
    before: UUID | Unset = UNSET,
    as_: ListAffiliateSalesAs | Unset = UNSET,
) -> Response[AffiliateSalesPage | Error]:
    """Your sales, one row each, with the publisher's own click ids.

     Gated on `affiliate.view`. The acting affiliate's commission rows (clawbacks as negative rows) over
    the last `days` days, newest first, 200 per page (`before` = the last `sale_id` of the previous
    page). Each carries the publisher click ids from the customer's first touch (`subid1`..`irclickid`)
    and the campaign link's sub-id, so a publisher or network reconciles on its own id. A sale never
    names the customer. `as=csv` returns the same page as a CSV file (AF-2-07).

    Args:
        org_id (UUID | Unset):
        days (int | Unset):  Default: 90.
        before (UUID | Unset):
        as_ (ListAffiliateSalesAs | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateSalesPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
        before=before,
        as_=as_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 90,
    before: UUID | Unset = UNSET,
    as_: ListAffiliateSalesAs | Unset = UNSET,
) -> AffiliateSalesPage | Error | None:
    """Your sales, one row each, with the publisher's own click ids.

     Gated on `affiliate.view`. The acting affiliate's commission rows (clawbacks as negative rows) over
    the last `days` days, newest first, 200 per page (`before` = the last `sale_id` of the previous
    page). Each carries the publisher click ids from the customer's first touch (`subid1`..`irclickid`)
    and the campaign link's sub-id, so a publisher or network reconciles on its own id. A sale never
    names the customer. `as=csv` returns the same page as a CSV file (AF-2-07).

    Args:
        org_id (UUID | Unset):
        days (int | Unset):  Default: 90.
        before (UUID | Unset):
        as_ (ListAffiliateSalesAs | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateSalesPage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        days=days,
        before=before,
        as_=as_,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 90,
    before: UUID | Unset = UNSET,
    as_: ListAffiliateSalesAs | Unset = UNSET,
) -> Response[AffiliateSalesPage | Error]:
    """Your sales, one row each, with the publisher's own click ids.

     Gated on `affiliate.view`. The acting affiliate's commission rows (clawbacks as negative rows) over
    the last `days` days, newest first, 200 per page (`before` = the last `sale_id` of the previous
    page). Each carries the publisher click ids from the customer's first touch (`subid1`..`irclickid`)
    and the campaign link's sub-id, so a publisher or network reconciles on its own id. A sale never
    names the customer. `as=csv` returns the same page as a CSV file (AF-2-07).

    Args:
        org_id (UUID | Unset):
        days (int | Unset):  Default: 90.
        before (UUID | Unset):
        as_ (ListAffiliateSalesAs | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateSalesPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        days=days,
        before=before,
        as_=as_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    days: int | Unset = 90,
    before: UUID | Unset = UNSET,
    as_: ListAffiliateSalesAs | Unset = UNSET,
) -> AffiliateSalesPage | Error | None:
    """Your sales, one row each, with the publisher's own click ids.

     Gated on `affiliate.view`. The acting affiliate's commission rows (clawbacks as negative rows) over
    the last `days` days, newest first, 200 per page (`before` = the last `sale_id` of the previous
    page). Each carries the publisher click ids from the customer's first touch (`subid1`..`irclickid`)
    and the campaign link's sub-id, so a publisher or network reconciles on its own id. A sale never
    names the customer. `as=csv` returns the same page as a CSV file (AF-2-07).

    Args:
        org_id (UUID | Unset):
        days (int | Unset):  Default: 90.
        before (UUID | Unset):
        as_ (ListAffiliateSalesAs | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateSalesPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            days=days,
            before=before,
            as_=as_,
        )
    ).parsed
