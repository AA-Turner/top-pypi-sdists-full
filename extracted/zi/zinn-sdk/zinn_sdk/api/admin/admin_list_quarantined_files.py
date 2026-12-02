from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_list_quarantined_files_response_200 import AdminListQuarantinedFilesResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/security/quarantine",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminListQuarantinedFilesResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminListQuarantinedFilesResponse200.from_dict(response.json())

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
) -> Response[AdminListQuarantinedFilesResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminListQuarantinedFilesResponse200 | Error]:
    """Files the platform moved out of public reach (phishing pages, owner D22).

     Every malware finding the platform quarantined: a phishing page moved from the site's public folder
    into the hosting account's `zinn-quarantine` folder — kept, never deleted — with the account owner
    e-mailed what, where and why (Q71). Newest first, bounded to 100 rows (`page.has_more`). Requires
    staff `hosting.security.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListQuarantinedFilesResponse200 | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminListQuarantinedFilesResponse200 | Error | None:
    """Files the platform moved out of public reach (phishing pages, owner D22).

     Every malware finding the platform quarantined: a phishing page moved from the site's public folder
    into the hosting account's `zinn-quarantine` folder — kept, never deleted — with the account owner
    e-mailed what, where and why (Q71). Newest first, bounded to 100 rows (`page.has_more`). Requires
    staff `hosting.security.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListQuarantinedFilesResponse200 | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminListQuarantinedFilesResponse200 | Error]:
    """Files the platform moved out of public reach (phishing pages, owner D22).

     Every malware finding the platform quarantined: a phishing page moved from the site's public folder
    into the hosting account's `zinn-quarantine` folder — kept, never deleted — with the account owner
    e-mailed what, where and why (Q71). Newest first, bounded to 100 rows (`page.has_more`). Requires
    staff `hosting.security.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListQuarantinedFilesResponse200 | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminListQuarantinedFilesResponse200 | Error | None:
    """Files the platform moved out of public reach (phishing pages, owner D22).

     Every malware finding the platform quarantined: a phishing page moved from the site's public folder
    into the hosting account's `zinn-quarantine` folder — kept, never deleted — with the account owner
    e-mailed what, where and why (Q71). Newest first, bounded to 100 rows (`page.has_more`). Requires
    staff `hosting.security.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListQuarantinedFilesResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
