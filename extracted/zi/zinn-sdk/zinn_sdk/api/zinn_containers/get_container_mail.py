from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_mail import ContainerMail
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/mail".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContainerMail | Error | None:
    if response.status_code == 200:
        response_200 = ContainerMail.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerMail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerMail | Error]:
    """The free mailbox on a paid app's own domain.

     Gated on `sites.view`. Every paid Zinn® Deploy plan includes one 1 GB mailbox on the app's own
    domain. `included` is false on the free plan (`reason: free_plan`, with `upgrade_to`); a paid app
    with no own domain answers `reason: no_domain`. `domains` lists each own domain and the domain it
    sits under; `service` is the mail service on the first of them that has one, and `mailboxes` its
    mailboxes. The mailbox itself is created with the customer's own password through `createMailbox`;
    DNS records come from `getMailDnsRecords` and client settings from `getMailConnectionSettings`. No
    vendor or cluster call.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerMail | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerMail | Error | None:
    """The free mailbox on a paid app's own domain.

     Gated on `sites.view`. Every paid Zinn® Deploy plan includes one 1 GB mailbox on the app's own
    domain. `included` is false on the free plan (`reason: free_plan`, with `upgrade_to`); a paid app
    with no own domain answers `reason: no_domain`. `domains` lists each own domain and the domain it
    sits under; `service` is the mail service on the first of them that has one, and `mailboxes` its
    mailboxes. The mailbox itself is created with the customer's own password through `createMailbox`;
    DNS records come from `getMailDnsRecords` and client settings from `getMailConnectionSettings`. No
    vendor or cluster call.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerMail | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerMail | Error]:
    """The free mailbox on a paid app's own domain.

     Gated on `sites.view`. Every paid Zinn® Deploy plan includes one 1 GB mailbox on the app's own
    domain. `included` is false on the free plan (`reason: free_plan`, with `upgrade_to`); a paid app
    with no own domain answers `reason: no_domain`. `domains` lists each own domain and the domain it
    sits under; `service` is the mail service on the first of them that has one, and `mailboxes` its
    mailboxes. The mailbox itself is created with the customer's own password through `createMailbox`;
    DNS records come from `getMailDnsRecords` and client settings from `getMailConnectionSettings`. No
    vendor or cluster call.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerMail | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerMail | Error | None:
    """The free mailbox on a paid app's own domain.

     Gated on `sites.view`. Every paid Zinn® Deploy plan includes one 1 GB mailbox on the app's own
    domain. `included` is false on the free plan (`reason: free_plan`, with `upgrade_to`); a paid app
    with no own domain answers `reason: no_domain`. `domains` lists each own domain and the domain it
    sits under; `service` is the mail service on the first of them that has one, and `mailboxes` its
    mailboxes. The mailbox itself is created with the customer's own password through `createMailbox`;
    DNS records come from `getMailDnsRecords` and client settings from `getMailConnectionSettings`. No
    vendor or cluster call.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerMail | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
