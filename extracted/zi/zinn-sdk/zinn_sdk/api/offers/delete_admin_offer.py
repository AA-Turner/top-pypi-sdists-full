from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    offer_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/offers/{offer_id}".format(
            offer_id=quote(str(offer_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove an offer (staff).

     ⛔ Its translation sources are retired in the same request. Deleting the row does not delete its
    translations, and orphan sources are `missing`, so the pipeline keeps paying to translate copy that
    no screen contains — the failure `docs/72` D13091 measured at 901 orphan sources and 51,357
    translation rows.

    ⚠️ Prefer switching an offer **off** to deleting it: off is reversible and keeps the translations,
    deletion is neither. Requires `notices.manage`.

    Args:
        offer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        offer_id=offer_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove an offer (staff).

     ⛔ Its translation sources are retired in the same request. Deleting the row does not delete its
    translations, and orphan sources are `missing`, so the pipeline keeps paying to translate copy that
    no screen contains — the failure `docs/72` D13091 measured at 901 orphan sources and 51,357
    translation rows.

    ⚠️ Prefer switching an offer **off** to deleting it: off is reversible and keeps the translations,
    deletion is neither. Requires `notices.manage`.

    Args:
        offer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        offer_id=offer_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove an offer (staff).

     ⛔ Its translation sources are retired in the same request. Deleting the row does not delete its
    translations, and orphan sources are `missing`, so the pipeline keeps paying to translate copy that
    no screen contains — the failure `docs/72` D13091 measured at 901 orphan sources and 51,357
    translation rows.

    ⚠️ Prefer switching an offer **off** to deleting it: off is reversible and keeps the translations,
    deletion is neither. Requires `notices.manage`.

    Args:
        offer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        offer_id=offer_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove an offer (staff).

     ⛔ Its translation sources are retired in the same request. Deleting the row does not delete its
    translations, and orphan sources are `missing`, so the pipeline keeps paying to translate copy that
    no screen contains — the failure `docs/72` D13091 measured at 901 orphan sources and 51,357
    translation rows.

    ⚠️ Prefer switching an offer **off** to deleting it: off is reversible and keeps the translations,
    deletion is neither. Requires `notices.manage`.

    Args:
        offer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            offer_id=offer_id,
            client=client,
        )
    ).parsed
