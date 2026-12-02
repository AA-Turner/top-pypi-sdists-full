from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_import_credential_list import AdminImportCredentialList
from ...models.error import Error
from ...types import UNSET, Response


def _get_kwargs(
    *,
    move_ref: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["move_ref"] = move_ref

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mail/import-credentials",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminImportCredentialList | Error | None:
    if response.status_code == 200:
        response_200 = AdminImportCredentialList.from_dict(response.json())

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
) -> Response[AdminImportCredentialList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    move_ref: str,
) -> Response[AdminImportCredentialList | Error]:
    """List every import credential of a move.

     Never carries a secret. Requires the staff key `platform.mail_relay.manage`.

    Args:
        move_ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminImportCredentialList | Error]
    """

    kwargs = _get_kwargs(
        move_ref=move_ref,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    move_ref: str,
) -> AdminImportCredentialList | Error | None:
    """List every import credential of a move.

     Never carries a secret. Requires the staff key `platform.mail_relay.manage`.

    Args:
        move_ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminImportCredentialList | Error
    """

    return sync_detailed(
        client=client,
        move_ref=move_ref,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    move_ref: str,
) -> Response[AdminImportCredentialList | Error]:
    """List every import credential of a move.

     Never carries a secret. Requires the staff key `platform.mail_relay.manage`.

    Args:
        move_ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminImportCredentialList | Error]
    """

    kwargs = _get_kwargs(
        move_ref=move_ref,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    move_ref: str,
) -> AdminImportCredentialList | Error | None:
    """List every import credential of a move.

     Never carries a secret. Requires the staff key `platform.mail_relay.manage`.

    Args:
        move_ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminImportCredentialList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            move_ref=move_ref,
        )
    ).parsed
