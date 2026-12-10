from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_domain_mailboxes import PartnerDomainMailboxes
from ...types import Response


def _get_kwargs(
    external_id: str,
    fqdn: str,
    local: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/domains/{fqdn}/mailboxes/{local}/set-password-link".format(
            external_id=quote(str(external_id), safe=""),
            fqdn=quote(str(fqdn), safe=""),
            local=quote(str(local), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerDomainMailboxes | None:
    if response.status_code == 200:
        response_200 = PartnerDomainMailboxes.from_dict(response.json())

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
) -> Response[Error | PartnerDomainMailboxes]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    fqdn: str,
    local: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerDomainMailboxes]:
    """E-mail a fresh set-password link for one mailbox (the older link stops working).

     Sends a new single-use set-password link to the mailbox's `set_password_email`; any earlier link is
    spent. At most 3 per mailbox per hour (`429`). `422` `not_created` while the mailbox does not exist
    yet. Requires `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):
        local (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerDomainMailboxes]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        fqdn=fqdn,
        local=local,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    fqdn: str,
    local: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerDomainMailboxes | None:
    """E-mail a fresh set-password link for one mailbox (the older link stops working).

     Sends a new single-use set-password link to the mailbox's `set_password_email`; any earlier link is
    spent. At most 3 per mailbox per hour (`429`). `422` `not_created` while the mailbox does not exist
    yet. Requires `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):
        local (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerDomainMailboxes
    """

    return sync_detailed(
        external_id=external_id,
        fqdn=fqdn,
        local=local,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    fqdn: str,
    local: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerDomainMailboxes]:
    """E-mail a fresh set-password link for one mailbox (the older link stops working).

     Sends a new single-use set-password link to the mailbox's `set_password_email`; any earlier link is
    spent. At most 3 per mailbox per hour (`429`). `422` `not_created` while the mailbox does not exist
    yet. Requires `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):
        local (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerDomainMailboxes]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        fqdn=fqdn,
        local=local,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    fqdn: str,
    local: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerDomainMailboxes | None:
    """E-mail a fresh set-password link for one mailbox (the older link stops working).

     Sends a new single-use set-password link to the mailbox's `set_password_email`; any earlier link is
    spent. At most 3 per mailbox per hour (`429`). `422` `not_created` while the mailbox does not exist
    yet. Requires `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):
        local (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerDomainMailboxes
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            fqdn=fqdn,
            local=local,
            client=client,
        )
    ).parsed
