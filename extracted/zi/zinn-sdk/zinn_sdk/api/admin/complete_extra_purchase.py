from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.complete_extra_purchase_body import CompleteExtraPurchaseBody
from ...models.error import Error
from ...models.staff_extra_purchase import StaffExtraPurchase
from ...types import UNSET, Response, Unset


def _get_kwargs(
    purchase_id: UUID,
    *,
    body: CompleteExtraPurchaseBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/extras/queue/{purchase_id}/complete".format(
            purchase_id=quote(str(purchase_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffExtraPurchase | None:
    if response.status_code == 200:
        response_200 = StaffExtraPurchase.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StaffExtraPurchase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteExtraPurchaseBody | Unset = UNSET,
) -> Response[Error | StaffExtraPurchase]:
    """A person did the work (staff).

     Marks a purchase delivered and emits `extra.fulfilled`. Requires staff + `extras.fulfil`.

    Idempotent: an already-completed purchase is returned untouched and no second event is emitted. A
    purchase in a state that cannot be completed answers **409**, which is what a colleague having just
    closed it looks like.

    An optional `note` is **appended** to the purchase's working notes, never replacing them: the
    automated driver writes there too, and overwriting would erase the record of what was actually done.

    Args:
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CompleteExtraPurchaseBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffExtraPurchase]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteExtraPurchaseBody | Unset = UNSET,
) -> Error | StaffExtraPurchase | None:
    """A person did the work (staff).

     Marks a purchase delivered and emits `extra.fulfilled`. Requires staff + `extras.fulfil`.

    Idempotent: an already-completed purchase is returned untouched and no second event is emitted. A
    purchase in a state that cannot be completed answers **409**, which is what a colleague having just
    closed it looks like.

    An optional `note` is **appended** to the purchase's working notes, never replacing them: the
    automated driver writes there too, and overwriting would erase the record of what was actually done.

    Args:
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CompleteExtraPurchaseBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffExtraPurchase
    """

    return sync_detailed(
        purchase_id=purchase_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteExtraPurchaseBody | Unset = UNSET,
) -> Response[Error | StaffExtraPurchase]:
    """A person did the work (staff).

     Marks a purchase delivered and emits `extra.fulfilled`. Requires staff + `extras.fulfil`.

    Idempotent: an already-completed purchase is returned untouched and no second event is emitted. A
    purchase in a state that cannot be completed answers **409**, which is what a colleague having just
    closed it looks like.

    An optional `note` is **appended** to the purchase's working notes, never replacing them: the
    automated driver writes there too, and overwriting would erase the record of what was actually done.

    Args:
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CompleteExtraPurchaseBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffExtraPurchase]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteExtraPurchaseBody | Unset = UNSET,
) -> Error | StaffExtraPurchase | None:
    """A person did the work (staff).

     Marks a purchase delivered and emits `extra.fulfilled`. Requires staff + `extras.fulfil`.

    Idempotent: an already-completed purchase is returned untouched and no second event is emitted. A
    purchase in a state that cannot be completed answers **409**, which is what a colleague having just
    closed it looks like.

    An optional `note` is **appended** to the purchase's working notes, never replacing them: the
    automated driver writes there too, and overwriting would erase the record of what was actually done.

    Args:
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CompleteExtraPurchaseBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffExtraPurchase
    """

    return (
        await asyncio_detailed(
            purchase_id=purchase_id,
            client=client,
            body=body,
        )
    ).parsed
