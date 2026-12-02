from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.egress_event_list import EgressEventList
from ...models.error import Error
from ...models.list_egress_events_kind import ListEgressEventsKind
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    service: str | Unset = UNSET,
    kind: ListEgressEventsKind | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["service"] = service

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/egress/events",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EgressEventList | Error | None:
    if response.status_code == 200:
        response_200 = EgressEventList.from_dict(response.json())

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
) -> Response[EgressEventList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    kind: ListEgressEventsKind | Unset = UNSET,
) -> Response[EgressEventList | Error]:
    """The outbound outcome feed — 429s, proxy failures, errors (staff).

     The append-only feed of outbound outcomes, newest first (capped), filterable by `service` and
    `kind`. Powers the "we're hitting 429s on X" visibility. Requires staff + `platform.egress.manage`.

    Args:
        service (str | Unset):
        kind (ListEgressEventsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressEventList | Error]
    """

    kwargs = _get_kwargs(
        service=service,
        kind=kind,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    kind: ListEgressEventsKind | Unset = UNSET,
) -> EgressEventList | Error | None:
    """The outbound outcome feed — 429s, proxy failures, errors (staff).

     The append-only feed of outbound outcomes, newest first (capped), filterable by `service` and
    `kind`. Powers the "we're hitting 429s on X" visibility. Requires staff + `platform.egress.manage`.

    Args:
        service (str | Unset):
        kind (ListEgressEventsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressEventList | Error
    """

    return sync_detailed(
        client=client,
        service=service,
        kind=kind,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    kind: ListEgressEventsKind | Unset = UNSET,
) -> Response[EgressEventList | Error]:
    """The outbound outcome feed — 429s, proxy failures, errors (staff).

     The append-only feed of outbound outcomes, newest first (capped), filterable by `service` and
    `kind`. Powers the "we're hitting 429s on X" visibility. Requires staff + `platform.egress.manage`.

    Args:
        service (str | Unset):
        kind (ListEgressEventsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressEventList | Error]
    """

    kwargs = _get_kwargs(
        service=service,
        kind=kind,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    kind: ListEgressEventsKind | Unset = UNSET,
) -> EgressEventList | Error | None:
    """The outbound outcome feed — 429s, proxy failures, errors (staff).

     The append-only feed of outbound outcomes, newest first (capped), filterable by `service` and
    `kind`. Powers the "we're hitting 429s on X" visibility. Requires staff + `platform.egress.manage`.

    Args:
        service (str | Unset):
        kind (ListEgressEventsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressEventList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            service=service,
            kind=kind,
        )
    ).parsed
