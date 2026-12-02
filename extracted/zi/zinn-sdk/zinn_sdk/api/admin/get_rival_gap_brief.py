from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_rival_gap_brief_open import GetRivalGapBriefOpen
from ...models.get_rival_gap_brief_response_200 import GetRivalGapBriefResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product: str | Unset = UNSET,
    days: int | Unset = 30,
    open_: GetRivalGapBriefOpen | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product"] = product

    params["days"] = days

    json_open_: str | Unset = UNSET
    if not isinstance(open_, Unset):
        json_open_ = open_.value

    params["open"] = json_open_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/rival-releases/brief",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetRivalGapBriefResponse200 | None:
    if response.status_code == 200:
        response_200 = GetRivalGapBriefResponse200.from_dict(response.json())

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
) -> Response[Error | GetRivalGapBriefResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product: str | Unset = UNSET,
    days: int | Unset = 30,
    open_: GetRivalGapBriefOpen | Unset = UNSET,
) -> Response[Error | GetRivalGapBriefResponse200]:
    """A ready-to-paste dev-session brief for the gaps rivals opened (staff).

     Plain text (no tables), grouped by our product: every capability a rival release found in the last
    `days` added that none of our feature records covers and no ruling in `docs/plugins-overhaul/rival-
    gap-rulings.json` closes, with the rival, version and changelog link (a `planned` ruling stays
    listed, marked "on the backlog"). `open=1` lists every open gap however old, ignoring `days`
    (docs/989 §3a). Empty text when there are no gaps. Requires staff + `ops.deploys.read`.

    Args:
        product (str | Unset):
        days (int | Unset):  Default: 30.
        open_ (GetRivalGapBriefOpen | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetRivalGapBriefResponse200]
    """

    kwargs = _get_kwargs(
        product=product,
        days=days,
        open_=open_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product: str | Unset = UNSET,
    days: int | Unset = 30,
    open_: GetRivalGapBriefOpen | Unset = UNSET,
) -> Error | GetRivalGapBriefResponse200 | None:
    """A ready-to-paste dev-session brief for the gaps rivals opened (staff).

     Plain text (no tables), grouped by our product: every capability a rival release found in the last
    `days` added that none of our feature records covers and no ruling in `docs/plugins-overhaul/rival-
    gap-rulings.json` closes, with the rival, version and changelog link (a `planned` ruling stays
    listed, marked "on the backlog"). `open=1` lists every open gap however old, ignoring `days`
    (docs/989 §3a). Empty text when there are no gaps. Requires staff + `ops.deploys.read`.

    Args:
        product (str | Unset):
        days (int | Unset):  Default: 30.
        open_ (GetRivalGapBriefOpen | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetRivalGapBriefResponse200
    """

    return sync_detailed(
        client=client,
        product=product,
        days=days,
        open_=open_,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product: str | Unset = UNSET,
    days: int | Unset = 30,
    open_: GetRivalGapBriefOpen | Unset = UNSET,
) -> Response[Error | GetRivalGapBriefResponse200]:
    """A ready-to-paste dev-session brief for the gaps rivals opened (staff).

     Plain text (no tables), grouped by our product: every capability a rival release found in the last
    `days` added that none of our feature records covers and no ruling in `docs/plugins-overhaul/rival-
    gap-rulings.json` closes, with the rival, version and changelog link (a `planned` ruling stays
    listed, marked "on the backlog"). `open=1` lists every open gap however old, ignoring `days`
    (docs/989 §3a). Empty text when there are no gaps. Requires staff + `ops.deploys.read`.

    Args:
        product (str | Unset):
        days (int | Unset):  Default: 30.
        open_ (GetRivalGapBriefOpen | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetRivalGapBriefResponse200]
    """

    kwargs = _get_kwargs(
        product=product,
        days=days,
        open_=open_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product: str | Unset = UNSET,
    days: int | Unset = 30,
    open_: GetRivalGapBriefOpen | Unset = UNSET,
) -> Error | GetRivalGapBriefResponse200 | None:
    """A ready-to-paste dev-session brief for the gaps rivals opened (staff).

     Plain text (no tables), grouped by our product: every capability a rival release found in the last
    `days` added that none of our feature records covers and no ruling in `docs/plugins-overhaul/rival-
    gap-rulings.json` closes, with the rival, version and changelog link (a `planned` ruling stays
    listed, marked "on the backlog"). `open=1` lists every open gap however old, ignoring `days`
    (docs/989 §3a). Empty text when there are no gaps. Requires staff + `ops.deploys.read`.

    Args:
        product (str | Unset):
        days (int | Unset):  Default: 30.
        open_ (GetRivalGapBriefOpen | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetRivalGapBriefResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            product=product,
            days=days,
            open_=open_,
        )
    ).parsed
