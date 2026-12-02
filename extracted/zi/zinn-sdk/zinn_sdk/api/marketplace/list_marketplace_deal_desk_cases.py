from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_marketplace_deal_desk_cases_kind import ListMarketplaceDealDeskCasesKind
from ...models.list_marketplace_deal_desk_cases_response_200 import ListMarketplaceDealDeskCasesResponse200
from ...models.list_marketplace_deal_desk_cases_stage import ListMarketplaceDealDeskCasesStage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    stage: ListMarketplaceDealDeskCasesStage | Unset = UNSET,
    assigned: str | Unset = UNSET,
    kind: ListMarketplaceDealDeskCasesKind | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_stage: str | Unset = UNSET
    if not isinstance(stage, Unset):
        json_stage = stage.value

    params["stage"] = json_stage

    params["assigned"] = assigned

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/deal-desk/cases",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListMarketplaceDealDeskCasesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListMarketplaceDealDeskCasesResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListMarketplaceDealDeskCasesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    stage: ListMarketplaceDealDeskCasesStage | Unset = UNSET,
    assigned: str | Unset = UNSET,
    kind: ListMarketplaceDealDeskCasesKind | Unset = UNSET,
) -> Response[Error | ListMarketplaceDealDeskCasesResponse200]:
    """The deal desk's queue of business deals of USD 100,000 or more (staff).

     s1014 L69 (docs/1068 §9d). marketplace.view or marketplace.manage. Newest first. `stage`: one stage,
    `open` (not won or lost) or `closed`; `assigned`: `me`, `unassigned` or a staff user id; `kind`:
    `large_deal` (free help) or `managed_sale` (the paid add-on, docs/1068 §9e). Each case carries the
    negotiation's newest offer state.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        stage (ListMarketplaceDealDeskCasesStage | Unset):
        assigned (str | Unset):
        kind (ListMarketplaceDealDeskCasesKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceDealDeskCasesResponse200]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        stage=stage,
        assigned=assigned,
        kind=kind,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    stage: ListMarketplaceDealDeskCasesStage | Unset = UNSET,
    assigned: str | Unset = UNSET,
    kind: ListMarketplaceDealDeskCasesKind | Unset = UNSET,
) -> Error | ListMarketplaceDealDeskCasesResponse200 | None:
    """The deal desk's queue of business deals of USD 100,000 or more (staff).

     s1014 L69 (docs/1068 §9d). marketplace.view or marketplace.manage. Newest first. `stage`: one stage,
    `open` (not won or lost) or `closed`; `assigned`: `me`, `unassigned` or a staff user id; `kind`:
    `large_deal` (free help) or `managed_sale` (the paid add-on, docs/1068 §9e). Each case carries the
    negotiation's newest offer state.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        stage (ListMarketplaceDealDeskCasesStage | Unset):
        assigned (str | Unset):
        kind (ListMarketplaceDealDeskCasesKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceDealDeskCasesResponse200
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        stage=stage,
        assigned=assigned,
        kind=kind,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    stage: ListMarketplaceDealDeskCasesStage | Unset = UNSET,
    assigned: str | Unset = UNSET,
    kind: ListMarketplaceDealDeskCasesKind | Unset = UNSET,
) -> Response[Error | ListMarketplaceDealDeskCasesResponse200]:
    """The deal desk's queue of business deals of USD 100,000 or more (staff).

     s1014 L69 (docs/1068 §9d). marketplace.view or marketplace.manage. Newest first. `stage`: one stage,
    `open` (not won or lost) or `closed`; `assigned`: `me`, `unassigned` or a staff user id; `kind`:
    `large_deal` (free help) or `managed_sale` (the paid add-on, docs/1068 §9e). Each case carries the
    negotiation's newest offer state.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        stage (ListMarketplaceDealDeskCasesStage | Unset):
        assigned (str | Unset):
        kind (ListMarketplaceDealDeskCasesKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceDealDeskCasesResponse200]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        stage=stage,
        assigned=assigned,
        kind=kind,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    stage: ListMarketplaceDealDeskCasesStage | Unset = UNSET,
    assigned: str | Unset = UNSET,
    kind: ListMarketplaceDealDeskCasesKind | Unset = UNSET,
) -> Error | ListMarketplaceDealDeskCasesResponse200 | None:
    """The deal desk's queue of business deals of USD 100,000 or more (staff).

     s1014 L69 (docs/1068 §9d). marketplace.view or marketplace.manage. Newest first. `stage`: one stage,
    `open` (not won or lost) or `closed`; `assigned`: `me`, `unassigned` or a staff user id; `kind`:
    `large_deal` (free help) or `managed_sale` (the paid add-on, docs/1068 §9e). Each case carries the
    negotiation's newest offer state.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        stage (ListMarketplaceDealDeskCasesStage | Unset):
        assigned (str | Unset):
        kind (ListMarketplaceDealDeskCasesKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceDealDeskCasesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            stage=stage,
            assigned=assigned,
            kind=kind,
        )
    ).parsed
