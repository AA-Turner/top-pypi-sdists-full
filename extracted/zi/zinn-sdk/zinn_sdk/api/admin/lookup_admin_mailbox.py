from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.lookup_admin_mailbox_response_200 import LookupAdminMailboxResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    address: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["address"] = address

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mail/mailboxes",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LookupAdminMailboxResponse200 | None:
    if response.status_code == 200:
        response_200 = LookupAdminMailboxResponse200.from_dict(response.json())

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
) -> Response[Error | LookupAdminMailboxResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    address: str,
) -> Response[Error | LookupAdminMailboxResponse200]:
    """Find a mailbox's id by its exact address.

     For a mail copy, which knows addresses while the import-credential calls are keyed on the mailbox id
    (docs/1109 §8). Exact address only. Requires the staff key `platform.mail_relay.manage`.

    Args:
        address (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LookupAdminMailboxResponse200]
    """

    kwargs = _get_kwargs(
        address=address,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    address: str,
) -> Error | LookupAdminMailboxResponse200 | None:
    """Find a mailbox's id by its exact address.

     For a mail copy, which knows addresses while the import-credential calls are keyed on the mailbox id
    (docs/1109 §8). Exact address only. Requires the staff key `platform.mail_relay.manage`.

    Args:
        address (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LookupAdminMailboxResponse200
    """

    return sync_detailed(
        client=client,
        address=address,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    address: str,
) -> Response[Error | LookupAdminMailboxResponse200]:
    """Find a mailbox's id by its exact address.

     For a mail copy, which knows addresses while the import-credential calls are keyed on the mailbox id
    (docs/1109 §8). Exact address only. Requires the staff key `platform.mail_relay.manage`.

    Args:
        address (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LookupAdminMailboxResponse200]
    """

    kwargs = _get_kwargs(
        address=address,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    address: str,
) -> Error | LookupAdminMailboxResponse200 | None:
    """Find a mailbox's id by its exact address.

     For a mail copy, which knows addresses while the import-credential calls are keyed on the mailbox id
    (docs/1109 §8). Exact address only. Requires the staff key `platform.mail_relay.manage`.

    Args:
        address (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LookupAdminMailboxResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            address=address,
        )
    ).parsed
