from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    code: str,
    *,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_mailbox_id: str | Unset = UNSET
    if not isinstance(mailbox_id, Unset):
        json_mailbox_id = str(mailbox_id)
    params["mailbox_id"] = json_mailbox_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/extras/{code}/tier-change".format(
            code=quote(str(code), safe=""),
        ),
        "params": params,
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
    code: str,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Response[Any | Error]:
    """Withdraw a switch to this tier chosen for the next renewal.

     Q321. The held tier renews as itself. `404` when this tier was not chosen. Requires
    `billing.payment.manage`.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        site_id=site_id,
        mailbox_id=mailbox_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Any | Error | None:
    """Withdraw a switch to this tier chosen for the next renewal.

     Q321. The held tier renews as itself. `404` when this tier was not chosen. Requires
    `billing.payment.manage`.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        code=code,
        client=client,
        site_id=site_id,
        mailbox_id=mailbox_id,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Response[Any | Error]:
    """Withdraw a switch to this tier chosen for the next renewal.

     Q321. The held tier renews as itself. `404` when this tier was not chosen. Requires
    `billing.payment.manage`.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        site_id=site_id,
        mailbox_id=mailbox_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Any | Error | None:
    """Withdraw a switch to this tier chosen for the next renewal.

     Q321. The held tier renews as itself. `404` when this tier was not chosen. Requires
    `billing.payment.manage`.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            site_id=site_id,
            mailbox_id=mailbox_id,
        )
    ).parsed
