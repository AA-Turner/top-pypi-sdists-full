from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.account_import import AccountImport
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    import_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/migrations/account-imports/{import_id}".format(
            import_id=quote(str(import_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AccountImport | Error | None:
    if response.status_code == 200:
        response_200 = AccountImport.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AccountImport | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AccountImport | Error]:
    """Every picked site's state in a whole-account import.

     One row per picked site: the item's outcome (`pending`, `succeeded`, `failed`, `skipped`) with its
    machine `error_code` and keyed `refusal` for a failure, and, once the site exists, its `site_id` and
    its migration's `status` (the copy itself runs for hours on the site's own migration; poll that for
    its detail). Scoped to the caller's own organisations - another tenant's import is a 404. Requires
    `hosting.import.manage`.

    Args:
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountImport | Error]
    """

    kwargs = _get_kwargs(
        import_id=import_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AccountImport | Error | None:
    """Every picked site's state in a whole-account import.

     One row per picked site: the item's outcome (`pending`, `succeeded`, `failed`, `skipped`) with its
    machine `error_code` and keyed `refusal` for a failure, and, once the site exists, its `site_id` and
    its migration's `status` (the copy itself runs for hours on the site's own migration; poll that for
    its detail). Scoped to the caller's own organisations - another tenant's import is a 404. Requires
    `hosting.import.manage`.

    Args:
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountImport | Error
    """

    return sync_detailed(
        import_id=import_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AccountImport | Error]:
    """Every picked site's state in a whole-account import.

     One row per picked site: the item's outcome (`pending`, `succeeded`, `failed`, `skipped`) with its
    machine `error_code` and keyed `refusal` for a failure, and, once the site exists, its `site_id` and
    its migration's `status` (the copy itself runs for hours on the site's own migration; poll that for
    its detail). Scoped to the caller's own organisations - another tenant's import is a 404. Requires
    `hosting.import.manage`.

    Args:
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountImport | Error]
    """

    kwargs = _get_kwargs(
        import_id=import_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AccountImport | Error | None:
    """Every picked site's state in a whole-account import.

     One row per picked site: the item's outcome (`pending`, `succeeded`, `failed`, `skipped`) with its
    machine `error_code` and keyed `refusal` for a failure, and, once the site exists, its `site_id` and
    its migration's `status` (the copy itself runs for hours on the site's own migration; poll that for
    its detail). Scoped to the caller's own organisations - another tenant's import is a 404. Requires
    `hosting.import.manage`.

    Args:
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountImport | Error
    """

    return (
        await asyncio_detailed(
            import_id=import_id,
            client=client,
        )
    ).parsed
