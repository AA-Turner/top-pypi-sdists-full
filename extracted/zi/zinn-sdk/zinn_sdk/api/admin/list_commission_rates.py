from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.commission_rate_list import CommissionRateList
from ...models.commission_scope import CommissionScope
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    scope: CommissionScope | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_scope: str | Unset = UNSET
    if not isinstance(scope, Unset):
        json_scope = scope.value

    params["scope"] = json_scope

    json_vendor_id: str | Unset = UNSET
    if not isinstance(vendor_id, Unset):
        json_vendor_id = str(vendor_id)
    params["vendor_id"] = json_vendor_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/commission-rates",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CommissionRateList | Error | None:
    if response.status_code == 200:
        response_200 = CommissionRateList.from_dict(response.json())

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
) -> Response[CommissionRateList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    scope: CommissionScope | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
) -> Response[CommissionRateList | Error]:
    """The dated commission rows, all four scopes (staff).

     docs/78 §10.1, the same discipline as `TaxRate`. ⛔ **No percentage literal lives in code or in a
    frontend string** — every surface that shows a rate resolves it from these rows, including the
    vendor dashboard's "you keep 85%" and any marketing figure.

    An override is an **additional, narrower row**, never an edit of the platform row. That is what
    makes one vendor's rate movable without touching the main rate.

    Args:
        scope (CommissionScope | Unset): The four scopes of docs/78 §10.1, from broadest to
            narrowest. Resolution takes the most specific row in force on the day.
        vendor_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CommissionRateList | Error]
    """

    kwargs = _get_kwargs(
        scope=scope,
        vendor_id=vendor_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    scope: CommissionScope | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
) -> CommissionRateList | Error | None:
    """The dated commission rows, all four scopes (staff).

     docs/78 §10.1, the same discipline as `TaxRate`. ⛔ **No percentage literal lives in code or in a
    frontend string** — every surface that shows a rate resolves it from these rows, including the
    vendor dashboard's "you keep 85%" and any marketing figure.

    An override is an **additional, narrower row**, never an edit of the platform row. That is what
    makes one vendor's rate movable without touching the main rate.

    Args:
        scope (CommissionScope | Unset): The four scopes of docs/78 §10.1, from broadest to
            narrowest. Resolution takes the most specific row in force on the day.
        vendor_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CommissionRateList | Error
    """

    return sync_detailed(
        client=client,
        scope=scope,
        vendor_id=vendor_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    scope: CommissionScope | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
) -> Response[CommissionRateList | Error]:
    """The dated commission rows, all four scopes (staff).

     docs/78 §10.1, the same discipline as `TaxRate`. ⛔ **No percentage literal lives in code or in a
    frontend string** — every surface that shows a rate resolves it from these rows, including the
    vendor dashboard's "you keep 85%" and any marketing figure.

    An override is an **additional, narrower row**, never an edit of the platform row. That is what
    makes one vendor's rate movable without touching the main rate.

    Args:
        scope (CommissionScope | Unset): The four scopes of docs/78 §10.1, from broadest to
            narrowest. Resolution takes the most specific row in force on the day.
        vendor_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CommissionRateList | Error]
    """

    kwargs = _get_kwargs(
        scope=scope,
        vendor_id=vendor_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    scope: CommissionScope | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
) -> CommissionRateList | Error | None:
    """The dated commission rows, all four scopes (staff).

     docs/78 §10.1, the same discipline as `TaxRate`. ⛔ **No percentage literal lives in code or in a
    frontend string** — every surface that shows a rate resolves it from these rows, including the
    vendor dashboard's "you keep 85%" and any marketing figure.

    An override is an **additional, narrower row**, never an edit of the platform row. That is what
    makes one vendor's rate movable without touching the main rate.

    Args:
        scope (CommissionScope | Unset): The four scopes of docs/78 §10.1, from broadest to
            narrowest. Resolution takes the most specific row in force on the day.
        vendor_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CommissionRateList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            scope=scope,
            vendor_id=vendor_id,
        )
    ).parsed
