from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_alerts import DomainAlerts
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domain-alerts",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DomainAlerts | Error | None:
    if response.status_code == 200:
        response_200 = DomainAlerts.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DomainAlerts | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainAlerts | Error]:
    """Domain alerts — the saved-search allowance, the plans and every saved search.

     Q321 (V1 parity, `pbn.ltd/domain-alerts/`). A saved search is the aged-domain list's own filters
    (`GET /v1/marketplace/aged-domains`), matched once a day; one e-mail per organisation names every
    domain newly on sale that matches and every one it was told about that is now at least 10% cheaper.
    Every organisation keeps `free` (1) active search with no plan; `domain_alerts_10` and
    `domain_alerts_50` (on the add-ons catalogue) add 10 and 50, summed. `allowed` is `null` and
    `unlimited` true for our own organisation. Paused searches are kept and do not count.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainAlerts | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> DomainAlerts | Error | None:
    """Domain alerts — the saved-search allowance, the plans and every saved search.

     Q321 (V1 parity, `pbn.ltd/domain-alerts/`). A saved search is the aged-domain list's own filters
    (`GET /v1/marketplace/aged-domains`), matched once a day; one e-mail per organisation names every
    domain newly on sale that matches and every one it was told about that is now at least 10% cheaper.
    Every organisation keeps `free` (1) active search with no plan; `domain_alerts_10` and
    `domain_alerts_50` (on the add-ons catalogue) add 10 and 50, summed. `allowed` is `null` and
    `unlimited` true for our own organisation. Paused searches are kept and do not count.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainAlerts | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainAlerts | Error]:
    """Domain alerts — the saved-search allowance, the plans and every saved search.

     Q321 (V1 parity, `pbn.ltd/domain-alerts/`). A saved search is the aged-domain list's own filters
    (`GET /v1/marketplace/aged-domains`), matched once a day; one e-mail per organisation names every
    domain newly on sale that matches and every one it was told about that is now at least 10% cheaper.
    Every organisation keeps `free` (1) active search with no plan; `domain_alerts_10` and
    `domain_alerts_50` (on the add-ons catalogue) add 10 and 50, summed. `allowed` is `null` and
    `unlimited` true for our own organisation. Paused searches are kept and do not count.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainAlerts | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> DomainAlerts | Error | None:
    """Domain alerts — the saved-search allowance, the plans and every saved search.

     Q321 (V1 parity, `pbn.ltd/domain-alerts/`). A saved search is the aged-domain list's own filters
    (`GET /v1/marketplace/aged-domains`), matched once a day; one e-mail per organisation names every
    domain newly on sale that matches and every one it was told about that is now at least 10% cheaper.
    Every organisation keeps `free` (1) active search with no plan; `domain_alerts_10` and
    `domain_alerts_50` (on the add-ons catalogue) add 10 and 50, summed. `allowed` is `null` and
    `unlimited` true for our own organisation. Paused searches are kept and do not count.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainAlerts | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
