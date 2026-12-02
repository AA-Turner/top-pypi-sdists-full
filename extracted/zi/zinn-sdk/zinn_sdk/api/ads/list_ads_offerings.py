from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_offering_kind import AdsOfferingKind
from ...models.error import Error
from ...models.list_ads_offerings_response_200 import ListAdsOfferingsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    kind: AdsOfferingKind | Unset = UNSET,
    tag: str | Unset = UNSET,
    archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["q"] = q

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params["tag"] = tag

    params["archived"] = archived

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/offerings",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsOfferingsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsOfferingsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | ListAdsOfferingsResponse200]:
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
    q: str | Unset = UNSET,
    kind: AdsOfferingKind | Unset = UNSET,
    tag: str | Unset = UNSET,
    archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListAdsOfferingsResponse200]:
    """Search the things the organisation advertises (sites, products, services, apps, locations, events,
    lead forms, offers).

     Gated on `ads.view` (za-290). No cap on how many an organisation has: the list is keyset paginated
    by name (`next_cursor`), filtered by `q` (name or host), `kind` and `tag`, and costs two queries per
    page whatever its size. Archived offerings are listed only with `archived=true`. `campaigns` is how
    many campaigns are assigned to each.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        kind (AdsOfferingKind | Unset):
        tag (str | Unset):
        archived (bool | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsOfferingsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        kind=kind,
        tag=tag,
        archived=archived,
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
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    kind: AdsOfferingKind | Unset = UNSET,
    tag: str | Unset = UNSET,
    archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListAdsOfferingsResponse200 | None:
    """Search the things the organisation advertises (sites, products, services, apps, locations, events,
    lead forms, offers).

     Gated on `ads.view` (za-290). No cap on how many an organisation has: the list is keyset paginated
    by name (`next_cursor`), filtered by `q` (name or host), `kind` and `tag`, and costs two queries per
    page whatever its size. Archived offerings are listed only with `archived=true`. `campaigns` is how
    many campaigns are assigned to each.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        kind (AdsOfferingKind | Unset):
        tag (str | Unset):
        archived (bool | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsOfferingsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        q=q,
        kind=kind,
        tag=tag,
        archived=archived,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    kind: AdsOfferingKind | Unset = UNSET,
    tag: str | Unset = UNSET,
    archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListAdsOfferingsResponse200]:
    """Search the things the organisation advertises (sites, products, services, apps, locations, events,
    lead forms, offers).

     Gated on `ads.view` (za-290). No cap on how many an organisation has: the list is keyset paginated
    by name (`next_cursor`), filtered by `q` (name or host), `kind` and `tag`, and costs two queries per
    page whatever its size. Archived offerings are listed only with `archived=true`. `campaigns` is how
    many campaigns are assigned to each.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        kind (AdsOfferingKind | Unset):
        tag (str | Unset):
        archived (bool | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsOfferingsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        kind=kind,
        tag=tag,
        archived=archived,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    kind: AdsOfferingKind | Unset = UNSET,
    tag: str | Unset = UNSET,
    archived: bool | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListAdsOfferingsResponse200 | None:
    """Search the things the organisation advertises (sites, products, services, apps, locations, events,
    lead forms, offers).

     Gated on `ads.view` (za-290). No cap on how many an organisation has: the list is keyset paginated
    by name (`next_cursor`), filtered by `q` (name or host), `kind` and `tag`, and costs two queries per
    page whatever its size. Archived offerings are listed only with `archived=true`. `campaigns` is how
    many campaigns are assigned to each.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        kind (AdsOfferingKind | Unset):
        tag (str | Unset):
        archived (bool | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsOfferingsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            q=q,
            kind=kind,
            tag=tag,
            archived=archived,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
