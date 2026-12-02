from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.panel_licence import PanelLicence
from ...types import Response


def _get_kwargs(
    licence_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/panels/licences/{licence_id}".format(
            licence_id=quote(str(licence_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PanelLicence | None:
    if response.status_code == 200:
        response_200 = PanelLicence.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PanelLicence]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    licence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PanelLicence]:
    """Release a licence — the only thing that stops the charge.

     ⛔⛔ **Answers `503` and leaves the licence UNCHANGED if the supplier cannot be reached.** Reporting a
    release we did not achieve would remove the licence from every screen while the supplier kept
    billing for it — the orphan this product exists to prevent. Requires `billing.payment.manage`.

    Args:
        licence_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelLicence]
    """

    kwargs = _get_kwargs(
        licence_id=licence_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    licence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PanelLicence | None:
    """Release a licence — the only thing that stops the charge.

     ⛔⛔ **Answers `503` and leaves the licence UNCHANGED if the supplier cannot be reached.** Reporting a
    release we did not achieve would remove the licence from every screen while the supplier kept
    billing for it — the orphan this product exists to prevent. Requires `billing.payment.manage`.

    Args:
        licence_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelLicence
    """

    return sync_detailed(
        licence_id=licence_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    licence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PanelLicence]:
    """Release a licence — the only thing that stops the charge.

     ⛔⛔ **Answers `503` and leaves the licence UNCHANGED if the supplier cannot be reached.** Reporting a
    release we did not achieve would remove the licence from every screen while the supplier kept
    billing for it — the orphan this product exists to prevent. Requires `billing.payment.manage`.

    Args:
        licence_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelLicence]
    """

    kwargs = _get_kwargs(
        licence_id=licence_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    licence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PanelLicence | None:
    """Release a licence — the only thing that stops the charge.

     ⛔⛔ **Answers `503` and leaves the licence UNCHANGED if the supplier cannot be reached.** Reporting a
    release we did not achieve would remove the licence from every screen while the supplier kept
    billing for it — the orphan this product exists to prevent. Requires `billing.payment.manage`.

    Args:
        licence_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelLicence
    """

    return (
        await asyncio_detailed(
            licence_id=licence_id,
            client=client,
        )
    ).parsed
