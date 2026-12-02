from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_sync_period import XeroSyncPeriod
from ...models.xero_sync_preview import XeroSyncPreview
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: XeroSyncPeriod | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/accounting/xero/sync/preview",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | XeroSyncPreview | None:
    if response.status_code == 200:
        response_200 = XeroSyncPreview.from_dict(response.json())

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
) -> Response[Error | XeroSyncPreview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: XeroSyncPeriod | Unset = UNSET,
) -> Response[Error | XeroSyncPreview]:
    """What a Xero sync would post, without posting it (staff).

     docs/311 §5. The builder alone — it reaches Xero for nothing. Shows the summary documents, their
    settlement rails, their currencies and the VAT split before anything is written to real books.

    ⛔ The floor date is enforced in the builder, so a period starting before it is refused here exactly
    as it would be by the scheduled run. A report that is only safe when the operator picks the right
    period is not safe.

    Args:
        body (XeroSyncPeriod | Unset): The period to build. Both omitted means the current
            calendar month. ⛔ The floor date is not a field — it is enforced in the builder for every
            caller.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroSyncPreview]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: XeroSyncPeriod | Unset = UNSET,
) -> Error | XeroSyncPreview | None:
    """What a Xero sync would post, without posting it (staff).

     docs/311 §5. The builder alone — it reaches Xero for nothing. Shows the summary documents, their
    settlement rails, their currencies and the VAT split before anything is written to real books.

    ⛔ The floor date is enforced in the builder, so a period starting before it is refused here exactly
    as it would be by the scheduled run. A report that is only safe when the operator picks the right
    period is not safe.

    Args:
        body (XeroSyncPeriod | Unset): The period to build. Both omitted means the current
            calendar month. ⛔ The floor date is not a field — it is enforced in the builder for every
            caller.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroSyncPreview
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: XeroSyncPeriod | Unset = UNSET,
) -> Response[Error | XeroSyncPreview]:
    """What a Xero sync would post, without posting it (staff).

     docs/311 §5. The builder alone — it reaches Xero for nothing. Shows the summary documents, their
    settlement rails, their currencies and the VAT split before anything is written to real books.

    ⛔ The floor date is enforced in the builder, so a period starting before it is refused here exactly
    as it would be by the scheduled run. A report that is only safe when the operator picks the right
    period is not safe.

    Args:
        body (XeroSyncPeriod | Unset): The period to build. Both omitted means the current
            calendar month. ⛔ The floor date is not a field — it is enforced in the builder for every
            caller.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroSyncPreview]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: XeroSyncPeriod | Unset = UNSET,
) -> Error | XeroSyncPreview | None:
    """What a Xero sync would post, without posting it (staff).

     docs/311 §5. The builder alone — it reaches Xero for nothing. Shows the summary documents, their
    settlement rails, their currencies and the VAT split before anything is written to real books.

    ⛔ The floor date is enforced in the builder, so a period starting before it is refused here exactly
    as it would be by the scheduled run. A report that is only safe when the operator picks the right
    period is not safe.

    Args:
        body (XeroSyncPeriod | Unset): The period to build. Both omitted means the current
            calendar month. ⛔ The floor date is not a field — it is enforced in the builder for every
            caller.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroSyncPreview
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
