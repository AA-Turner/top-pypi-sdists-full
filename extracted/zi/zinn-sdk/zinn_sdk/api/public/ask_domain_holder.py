from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ask_domain_holder_response_200 import AskDomainHolderResponse200
from ...models.ask_domain_holder_response_404 import AskDomainHolderResponse404
from ...types import UNSET, Response


def _get_kwargs(
    *,
    domain: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["domain"] = domain

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/domain-holder/ask",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AskDomainHolderResponse200 | AskDomainHolderResponse404 | None:
    if response.status_code == 200:
        response_200 = AskDomainHolderResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = AskDomainHolderResponse404.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AskDomainHolderResponse200 | AskDomainHolderResponse404]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> Response[AskDomainHolderResponse200 | AskDomainHolderResponse404]:
    """May the holder-page edge serve (and obtain a certificate for) this hostname?

     The `ask` endpoint of the domain holder-page edge's on-demand TLS. Answers `200` only for a domain
    we hold a DNS zone for, with no site attached and not deleted, at its apex or `www`, and for `mta-
    sts.<domain>` while that domain's mail is leaving our relay; `404` for every other hostname. This is
    what stops the edge requesting certificates for arbitrary names that point at it. Deliberately not a
    delegation check: a parked domain pointed away and back shows its page again with no action.
    Unauthenticated and answered from our own rows only.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AskDomainHolderResponse200 | AskDomainHolderResponse404]
    """

    kwargs = _get_kwargs(
        domain=domain,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> AskDomainHolderResponse200 | AskDomainHolderResponse404 | None:
    """May the holder-page edge serve (and obtain a certificate for) this hostname?

     The `ask` endpoint of the domain holder-page edge's on-demand TLS. Answers `200` only for a domain
    we hold a DNS zone for, with no site attached and not deleted, at its apex or `www`, and for `mta-
    sts.<domain>` while that domain's mail is leaving our relay; `404` for every other hostname. This is
    what stops the edge requesting certificates for arbitrary names that point at it. Deliberately not a
    delegation check: a parked domain pointed away and back shows its page again with no action.
    Unauthenticated and answered from our own rows only.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AskDomainHolderResponse200 | AskDomainHolderResponse404
    """

    return sync_detailed(
        client=client,
        domain=domain,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> Response[AskDomainHolderResponse200 | AskDomainHolderResponse404]:
    """May the holder-page edge serve (and obtain a certificate for) this hostname?

     The `ask` endpoint of the domain holder-page edge's on-demand TLS. Answers `200` only for a domain
    we hold a DNS zone for, with no site attached and not deleted, at its apex or `www`, and for `mta-
    sts.<domain>` while that domain's mail is leaving our relay; `404` for every other hostname. This is
    what stops the edge requesting certificates for arbitrary names that point at it. Deliberately not a
    delegation check: a parked domain pointed away and back shows its page again with no action.
    Unauthenticated and answered from our own rows only.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AskDomainHolderResponse200 | AskDomainHolderResponse404]
    """

    kwargs = _get_kwargs(
        domain=domain,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
) -> AskDomainHolderResponse200 | AskDomainHolderResponse404 | None:
    """May the holder-page edge serve (and obtain a certificate for) this hostname?

     The `ask` endpoint of the domain holder-page edge's on-demand TLS. Answers `200` only for a domain
    we hold a DNS zone for, with no site attached and not deleted, at its apex or `www`, and for `mta-
    sts.<domain>` while that domain's mail is leaving our relay; `404` for every other hostname. This is
    what stops the edge requesting certificates for arbitrary names that point at it. Deliberately not a
    delegation check: a parked domain pointed away and back shows its page again with no action.
    Unauthenticated and answered from our own rows only.

    Args:
        domain (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AskDomainHolderResponse200 | AskDomainHolderResponse404
    """

    return (
        await asyncio_detailed(
            client=client,
            domain=domain,
        )
    ).parsed
