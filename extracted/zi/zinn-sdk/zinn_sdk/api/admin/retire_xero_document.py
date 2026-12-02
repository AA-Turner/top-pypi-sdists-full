from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_retire_result import XeroRetireResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    reference: str,
    *,
    credit_note: bool | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["credit_note"] = credit_note

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/accounting/xero/sync/documents/{reference}".format(
            reference=quote(str(reference), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | XeroRetireResult | None:
    if response.status_code == 200:
        response_200 = XeroRetireResult.from_dict(response.json())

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
) -> Response[Error | XeroRetireResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    reference: str,
    *,
    client: AuthenticatedClient | Client,
    credit_note: bool | Unset = UNSET,
) -> Response[Error | XeroRetireResult]:
    """Void or delete a document this integration created (staff).

     The owner's **test then delete** rule: the first post goes to one period, is verified in Xero, and
    is removed before going live.

    ⛔ Refuses any reference without this integration's own `ZD-` prefix. Zinn Hub® syncs into the same
    Xero organisation under `ZH-`, and the company's hand-entered documents carry neither — none of them
    are reachable from here.

    Args:
        reference (str):
        credit_note (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroRetireResult]
    """

    kwargs = _get_kwargs(
        reference=reference,
        credit_note=credit_note,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    reference: str,
    *,
    client: AuthenticatedClient | Client,
    credit_note: bool | Unset = UNSET,
) -> Error | XeroRetireResult | None:
    """Void or delete a document this integration created (staff).

     The owner's **test then delete** rule: the first post goes to one period, is verified in Xero, and
    is removed before going live.

    ⛔ Refuses any reference without this integration's own `ZD-` prefix. Zinn Hub® syncs into the same
    Xero organisation under `ZH-`, and the company's hand-entered documents carry neither — none of them
    are reachable from here.

    Args:
        reference (str):
        credit_note (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroRetireResult
    """

    return sync_detailed(
        reference=reference,
        client=client,
        credit_note=credit_note,
    ).parsed


async def asyncio_detailed(
    reference: str,
    *,
    client: AuthenticatedClient | Client,
    credit_note: bool | Unset = UNSET,
) -> Response[Error | XeroRetireResult]:
    """Void or delete a document this integration created (staff).

     The owner's **test then delete** rule: the first post goes to one period, is verified in Xero, and
    is removed before going live.

    ⛔ Refuses any reference without this integration's own `ZD-` prefix. Zinn Hub® syncs into the same
    Xero organisation under `ZH-`, and the company's hand-entered documents carry neither — none of them
    are reachable from here.

    Args:
        reference (str):
        credit_note (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroRetireResult]
    """

    kwargs = _get_kwargs(
        reference=reference,
        credit_note=credit_note,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    reference: str,
    *,
    client: AuthenticatedClient | Client,
    credit_note: bool | Unset = UNSET,
) -> Error | XeroRetireResult | None:
    """Void or delete a document this integration created (staff).

     The owner's **test then delete** rule: the first post goes to one period, is verified in Xero, and
    is removed before going live.

    ⛔ Refuses any reference without this integration's own `ZD-` prefix. Zinn Hub® syncs into the same
    Xero organisation under `ZH-`, and the company's hand-entered documents carry neither — none of them
    are reachable from here.

    Args:
        reference (str):
        credit_note (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroRetireResult
    """

    return (
        await asyncio_detailed(
            reference=reference,
            client=client,
            credit_note=credit_note,
        )
    ).parsed
