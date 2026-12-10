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
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/customers/{external_id}/domains/{fqdn}/mailboxes".format(
            external_id=quote(str(external_id), safe=""),
            fqdn=quote(str(fqdn), safe=""),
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
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerDomainMailboxes]:
    """Read the mailboxes you asked for on a customer's domain, and their state.

     The domain's mail state and, per mailbox you asked for, whether it exists and when its set-password
    link was sent. `404` when you asked for none on this domain for this customer. Requires
    `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerDomainMailboxes]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        fqdn=fqdn,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerDomainMailboxes | None:
    """Read the mailboxes you asked for on a customer's domain, and their state.

     The domain's mail state and, per mailbox you asked for, whether it exists and when its set-password
    link was sent. `404` when you asked for none on this domain for this customer. Requires
    `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerDomainMailboxes
    """

    return sync_detailed(
        external_id=external_id,
        fqdn=fqdn,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerDomainMailboxes]:
    """Read the mailboxes you asked for on a customer's domain, and their state.

     The domain's mail state and, per mailbox you asked for, whether it exists and when its set-password
    link was sent. `404` when you asked for none on this domain for this customer. Requires
    `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerDomainMailboxes]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        fqdn=fqdn,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerDomainMailboxes | None:
    """Read the mailboxes you asked for on a customer's domain, and their state.

     The domain's mail state and, per mailbox you asked for, whether it exists and when its set-password
    link was sent. `404` when you asked for none on this domain for this customer. Requires
    `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):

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
            client=client,
        )
    ).parsed
