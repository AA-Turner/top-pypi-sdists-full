from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_adhoc_charges_response_200 import ListAdhocChargesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    status: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["status"] = status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/billing/adhoc-charges",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdhocChargesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdhocChargesResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdhocChargesResponse200]:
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
    status: str | Unset = UNSET,
) -> Response[Error | ListAdhocChargesResponse200]:
    """Ad-hoc billing items across every customer (staff).

     Every charge a staff member has added by hand, newest first — the things no catalogue sells: a
    migration somebody ran, a build, a retainer, a licence recharge. Requires staff +
    `billing.entitlement.manage`.

    `unpaid` is the number worth acting on: money that was charged by hand and did not land, **per
    currency**, because adding minor units across currencies produces a figure that is not money in any
    of them.

    Args:
        org_id (UUID | Unset):
        status (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdhocChargesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: str | Unset = UNSET,
) -> Error | ListAdhocChargesResponse200 | None:
    """Ad-hoc billing items across every customer (staff).

     Every charge a staff member has added by hand, newest first — the things no catalogue sells: a
    migration somebody ran, a build, a retainer, a licence recharge. Requires staff +
    `billing.entitlement.manage`.

    `unpaid` is the number worth acting on: money that was charged by hand and did not land, **per
    currency**, because adding minor units across currencies produces a figure that is not money in any
    of them.

    Args:
        org_id (UUID | Unset):
        status (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdhocChargesResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        status=status,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: str | Unset = UNSET,
) -> Response[Error | ListAdhocChargesResponse200]:
    """Ad-hoc billing items across every customer (staff).

     Every charge a staff member has added by hand, newest first — the things no catalogue sells: a
    migration somebody ran, a build, a retainer, a licence recharge. Requires staff +
    `billing.entitlement.manage`.

    `unpaid` is the number worth acting on: money that was charged by hand and did not land, **per
    currency**, because adding minor units across currencies produces a figure that is not money in any
    of them.

    Args:
        org_id (UUID | Unset):
        status (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdhocChargesResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: str | Unset = UNSET,
) -> Error | ListAdhocChargesResponse200 | None:
    """Ad-hoc billing items across every customer (staff).

     Every charge a staff member has added by hand, newest first — the things no catalogue sells: a
    migration somebody ran, a build, a retainer, a licence recharge. Requires staff +
    `billing.entitlement.manage`.

    `unpaid` is the number worth acting on: money that was charged by hand and did not land, **per
    currency**, because adding minor units across currencies produces a figure that is not money in any
    of them.

    Args:
        org_id (UUID | Unset):
        status (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdhocChargesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            status=status,
        )
    ).parsed
