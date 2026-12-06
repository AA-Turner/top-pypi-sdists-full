from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_transfer_list import SiteTransferList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/transfers",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTransferList | None:
    if response.status_code == 200:
        response_200 = SiteTransferList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTransferList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTransferList]:
    """List every site transfer this account is a party to.

     Both directions in one list. `direction` is computed per request from the caller's own organizations
    — the same row is `outgoing` to one party and `incoming` to the other, so a stored direction would
    be wrong for one of its two readers. When the request names an organization the caller belongs to
    (`X-Zinn-Org`, or `org_id`), the list and each `direction` are read from that organization alone, so
    a person in both organizations sees the offer as `incoming` in the one receiving it.

    `org_ids` carries the caller's own organization ids. That is the value a customer gives to somebody
    who is transferring them a site: transfers are addressed by organization id rather than by email
    address, because resolving a recipient by email would turn the offer form into a way to discover
    whether an address has an account with us and whether it is in arrears.

    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransferList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTransferList | None:
    """List every site transfer this account is a party to.

     Both directions in one list. `direction` is computed per request from the caller's own organizations
    — the same row is `outgoing` to one party and `incoming` to the other, so a stored direction would
    be wrong for one of its two readers. When the request names an organization the caller belongs to
    (`X-Zinn-Org`, or `org_id`), the list and each `direction` are read from that organization alone, so
    a person in both organizations sees the offer as `incoming` in the one receiving it.

    `org_ids` carries the caller's own organization ids. That is the value a customer gives to somebody
    who is transferring them a site: transfers are addressed by organization id rather than by email
    address, because resolving a recipient by email would turn the offer form into a way to discover
    whether an address has an account with us and whether it is in arrears.

    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransferList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTransferList]:
    """List every site transfer this account is a party to.

     Both directions in one list. `direction` is computed per request from the caller's own organizations
    — the same row is `outgoing` to one party and `incoming` to the other, so a stored direction would
    be wrong for one of its two readers. When the request names an organization the caller belongs to
    (`X-Zinn-Org`, or `org_id`), the list and each `direction` are read from that organization alone, so
    a person in both organizations sees the offer as `incoming` in the one receiving it.

    `org_ids` carries the caller's own organization ids. That is the value a customer gives to somebody
    who is transferring them a site: transfers are addressed by organization id rather than by email
    address, because resolving a recipient by email would turn the offer form into a way to discover
    whether an address has an account with us and whether it is in arrears.

    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransferList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTransferList | None:
    """List every site transfer this account is a party to.

     Both directions in one list. `direction` is computed per request from the caller's own organizations
    — the same row is `outgoing` to one party and `incoming` to the other, so a stored direction would
    be wrong for one of its two readers. When the request names an organization the caller belongs to
    (`X-Zinn-Org`, or `org_id`), the list and each `direction` are read from that organization alone, so
    a person in both organizations sees the offer as `incoming` in the one receiving it.

    `org_ids` carries the caller's own organization ids. That is the value a customer gives to somebody
    who is transferring them a site: transfers are addressed by organization id rather than by email
    address, because resolving a recipient by email would turn the offer form into a way to discover
    whether an address has an account with us and whether it is in arrears.

    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransferList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
