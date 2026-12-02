import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.unbilled_time import UnbilledTime
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    client_id: UUID | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_client_id: str | Unset = UNSET
    if not isinstance(client_id, Unset):
        json_client_id = str(client_id)
    params["client_id"] = json_client_id

    json_until: str | Unset = UNSET
    if not isinstance(until, Unset):
        json_until = until.isoformat()
    params["until"] = json_until

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/time/unbilled",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | UnbilledTime | None:
    if response.status_code == 200:
        response_200 = UnbilledTime.from_dict(response.json())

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
) -> Response[Error | UnbilledTime]:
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
    client_id: UUID | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
) -> Response[Error | UnbilledTime]:
    """What is outstanding, per client and currency.

     The **same** figure a threshold trigger fires on — one function, deliberately, because two
    implementations of "how much is outstanding" is how a client is shown £900 and invoiced £1,100.

    `unpriced_minutes` is reported separately from the money: hours logged against work with no rate
    card are not worth zero, they are unpriced, and an agency that cannot see them will not fix them.
    `can_bill` says whether the invoicing suite is reachable at all, so the console never offers a Bill-
    now button that can only refuse.

    Args:
        org_id (UUID | Unset):
        client_id (UUID | Unset):
        until (datetime.date | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UnbilledTime]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        client_id=client_id,
        until=until,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    client_id: UUID | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
) -> Error | UnbilledTime | None:
    """What is outstanding, per client and currency.

     The **same** figure a threshold trigger fires on — one function, deliberately, because two
    implementations of "how much is outstanding" is how a client is shown £900 and invoiced £1,100.

    `unpriced_minutes` is reported separately from the money: hours logged against work with no rate
    card are not worth zero, they are unpriced, and an agency that cannot see them will not fix them.
    `can_bill` says whether the invoicing suite is reachable at all, so the console never offers a Bill-
    now button that can only refuse.

    Args:
        org_id (UUID | Unset):
        client_id (UUID | Unset):
        until (datetime.date | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UnbilledTime
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        client_id=client_id,
        until=until,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    client_id: UUID | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
) -> Response[Error | UnbilledTime]:
    """What is outstanding, per client and currency.

     The **same** figure a threshold trigger fires on — one function, deliberately, because two
    implementations of "how much is outstanding" is how a client is shown £900 and invoiced £1,100.

    `unpriced_minutes` is reported separately from the money: hours logged against work with no rate
    card are not worth zero, they are unpriced, and an agency that cannot see them will not fix them.
    `can_bill` says whether the invoicing suite is reachable at all, so the console never offers a Bill-
    now button that can only refuse.

    Args:
        org_id (UUID | Unset):
        client_id (UUID | Unset):
        until (datetime.date | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UnbilledTime]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        client_id=client_id,
        until=until,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    client_id: UUID | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
) -> Error | UnbilledTime | None:
    """What is outstanding, per client and currency.

     The **same** figure a threshold trigger fires on — one function, deliberately, because two
    implementations of "how much is outstanding" is how a client is shown £900 and invoiced £1,100.

    `unpriced_minutes` is reported separately from the money: hours logged against work with no rate
    card are not worth zero, they are unpriced, and an agency that cannot see them will not fix them.
    `can_bill` says whether the invoicing suite is reachable at all, so the console never offers a Bill-
    now button that can only refuse.

    Args:
        org_id (UUID | Unset):
        client_id (UUID | Unset):
        until (datetime.date | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UnbilledTime
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            client_id=client_id,
            until=until,
        )
    ).parsed
