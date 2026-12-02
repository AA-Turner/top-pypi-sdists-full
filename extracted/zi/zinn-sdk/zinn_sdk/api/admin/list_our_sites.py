from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_our_sites_response_200 import ListOurSitesResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/platform/our-sites",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListOurSitesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListOurSitesResponse200.from_dict(response.json())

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
) -> Response[Error | ListOurSitesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListOurSitesResponse200]:
    """The register of the sites Zinn® runs for itself (staff).

     Every name the platform owns for itself, with the URL to open it, how far it has got, and which
    provider account holds its DNS and CDN. Requires `platform.domains.view` granted through a staff org
    — the SAME key `listPlatformDomains` requires, because this is that same population read a second
    way and two keys for one population is a second thing to grant and a second thing to forget.

    ⚖️ Owner ruling 2026-09-15, opening the sub-site register: *"when a site goes live, it registers
    itself … so i do not forget about any of them"*.

    ⛔ **Derived, never a hand-typed table** — that clause of the ruling is the design. Every row comes
    from a platform `Domain` row and the `Site`/provider-account rows hanging off it, so a name the
    platform takes tomorrow appears here with nobody editing anything. ⛔ And it does not filter: there
    is no *"is this really a product site?"* predicate, because a predicate that is wrong drops a name
    from the one list whose purpose is that no name is dropped. `status` is what tells an infrastructure
    name apart from a product one.

    ⚠️ `status` is computed from **our own rows** and makes no vendor call, so the screen cannot be made
    slow or wrong by Cloudflare being unreachable. It answers *"what have we taken on and how far has it
    got"*; it is **not** a claim that the URL currently answers `200` — that is what uptime monitoring
    is for.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOurSitesResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListOurSitesResponse200 | None:
    """The register of the sites Zinn® runs for itself (staff).

     Every name the platform owns for itself, with the URL to open it, how far it has got, and which
    provider account holds its DNS and CDN. Requires `platform.domains.view` granted through a staff org
    — the SAME key `listPlatformDomains` requires, because this is that same population read a second
    way and two keys for one population is a second thing to grant and a second thing to forget.

    ⚖️ Owner ruling 2026-09-15, opening the sub-site register: *"when a site goes live, it registers
    itself … so i do not forget about any of them"*.

    ⛔ **Derived, never a hand-typed table** — that clause of the ruling is the design. Every row comes
    from a platform `Domain` row and the `Site`/provider-account rows hanging off it, so a name the
    platform takes tomorrow appears here with nobody editing anything. ⛔ And it does not filter: there
    is no *"is this really a product site?"* predicate, because a predicate that is wrong drops a name
    from the one list whose purpose is that no name is dropped. `status` is what tells an infrastructure
    name apart from a product one.

    ⚠️ `status` is computed from **our own rows** and makes no vendor call, so the screen cannot be made
    slow or wrong by Cloudflare being unreachable. It answers *"what have we taken on and how far has it
    got"*; it is **not** a claim that the URL currently answers `200` — that is what uptime monitoring
    is for.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOurSitesResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListOurSitesResponse200]:
    """The register of the sites Zinn® runs for itself (staff).

     Every name the platform owns for itself, with the URL to open it, how far it has got, and which
    provider account holds its DNS and CDN. Requires `platform.domains.view` granted through a staff org
    — the SAME key `listPlatformDomains` requires, because this is that same population read a second
    way and two keys for one population is a second thing to grant and a second thing to forget.

    ⚖️ Owner ruling 2026-09-15, opening the sub-site register: *"when a site goes live, it registers
    itself … so i do not forget about any of them"*.

    ⛔ **Derived, never a hand-typed table** — that clause of the ruling is the design. Every row comes
    from a platform `Domain` row and the `Site`/provider-account rows hanging off it, so a name the
    platform takes tomorrow appears here with nobody editing anything. ⛔ And it does not filter: there
    is no *"is this really a product site?"* predicate, because a predicate that is wrong drops a name
    from the one list whose purpose is that no name is dropped. `status` is what tells an infrastructure
    name apart from a product one.

    ⚠️ `status` is computed from **our own rows** and makes no vendor call, so the screen cannot be made
    slow or wrong by Cloudflare being unreachable. It answers *"what have we taken on and how far has it
    got"*; it is **not** a claim that the URL currently answers `200` — that is what uptime monitoring
    is for.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOurSitesResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListOurSitesResponse200 | None:
    """The register of the sites Zinn® runs for itself (staff).

     Every name the platform owns for itself, with the URL to open it, how far it has got, and which
    provider account holds its DNS and CDN. Requires `platform.domains.view` granted through a staff org
    — the SAME key `listPlatformDomains` requires, because this is that same population read a second
    way and two keys for one population is a second thing to grant and a second thing to forget.

    ⚖️ Owner ruling 2026-09-15, opening the sub-site register: *"when a site goes live, it registers
    itself … so i do not forget about any of them"*.

    ⛔ **Derived, never a hand-typed table** — that clause of the ruling is the design. Every row comes
    from a platform `Domain` row and the `Site`/provider-account rows hanging off it, so a name the
    platform takes tomorrow appears here with nobody editing anything. ⛔ And it does not filter: there
    is no *"is this really a product site?"* predicate, because a predicate that is wrong drops a name
    from the one list whose purpose is that no name is dropped. `status` is what tells an infrastructure
    name apart from a product one.

    ⚠️ `status` is computed from **our own rows** and makes no vendor call, so the screen cannot be made
    slow or wrong by Cloudflare being unreachable. It answers *"what have we taken on and how far has it
    got"*; it is **not** a claim that the URL currently answers `200` — that is what uptime monitoring
    is for.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOurSitesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
