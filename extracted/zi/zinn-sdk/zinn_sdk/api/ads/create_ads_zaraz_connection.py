from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_ads_zaraz_connection_body import CreateAdsZarazConnectionBody
from ...models.create_ads_zaraz_connection_response_201 import CreateAdsZarazConnectionResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CreateAdsZarazConnectionBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/zaraz/connections",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateAdsZarazConnectionResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateAdsZarazConnectionResponse201.from_dict(response.json())

        return response_201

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
) -> Response[CreateAdsZarazConnectionResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsZarazConnectionBody,
) -> Response[CreateAdsZarazConnectionResponse201 | Error]:
    """Connect one Cloudflare zone for Zaraz with a scoped token.

     za-131 (docs/1006 §88). Gated on `ads.manage`; audit action `ads.zaraz_connect`. The token must
    reach the zone and be able to READ and EDIT Zaraz on it (proved by reading the zone's Zaraz
    workflow, then a config PUT whose body can never be a config — Cloudflare answers 400 to a token
    with Zaraz Edit and 403 without; nothing is written). The token goes to Vault
    (`secret/orgs/<org>/ads/zaraz/<id>`) before the row is saved and is never stored in the database or
    returned. Connecting a zone again replaces its token. Refusals: `refusal.adsconnect.zaraz.<code>` —
    `tokenShape`, `tokenRejected`, `permissionMissing`, `zoneNotFound`, `rateLimited`, `unavailable`,
    `unexpected`, `vaultUnavailable`.

    Args:
        body (CreateAdsZarazConnectionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsZarazConnectionResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsZarazConnectionBody,
) -> CreateAdsZarazConnectionResponse201 | Error | None:
    """Connect one Cloudflare zone for Zaraz with a scoped token.

     za-131 (docs/1006 §88). Gated on `ads.manage`; audit action `ads.zaraz_connect`. The token must
    reach the zone and be able to READ and EDIT Zaraz on it (proved by reading the zone's Zaraz
    workflow, then a config PUT whose body can never be a config — Cloudflare answers 400 to a token
    with Zaraz Edit and 403 without; nothing is written). The token goes to Vault
    (`secret/orgs/<org>/ads/zaraz/<id>`) before the row is saved and is never stored in the database or
    returned. Connecting a zone again replaces its token. Refusals: `refusal.adsconnect.zaraz.<code>` —
    `tokenShape`, `tokenRejected`, `permissionMissing`, `zoneNotFound`, `rateLimited`, `unavailable`,
    `unexpected`, `vaultUnavailable`.

    Args:
        body (CreateAdsZarazConnectionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsZarazConnectionResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsZarazConnectionBody,
) -> Response[CreateAdsZarazConnectionResponse201 | Error]:
    """Connect one Cloudflare zone for Zaraz with a scoped token.

     za-131 (docs/1006 §88). Gated on `ads.manage`; audit action `ads.zaraz_connect`. The token must
    reach the zone and be able to READ and EDIT Zaraz on it (proved by reading the zone's Zaraz
    workflow, then a config PUT whose body can never be a config — Cloudflare answers 400 to a token
    with Zaraz Edit and 403 without; nothing is written). The token goes to Vault
    (`secret/orgs/<org>/ads/zaraz/<id>`) before the row is saved and is never stored in the database or
    returned. Connecting a zone again replaces its token. Refusals: `refusal.adsconnect.zaraz.<code>` —
    `tokenShape`, `tokenRejected`, `permissionMissing`, `zoneNotFound`, `rateLimited`, `unavailable`,
    `unexpected`, `vaultUnavailable`.

    Args:
        body (CreateAdsZarazConnectionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsZarazConnectionResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsZarazConnectionBody,
) -> CreateAdsZarazConnectionResponse201 | Error | None:
    """Connect one Cloudflare zone for Zaraz with a scoped token.

     za-131 (docs/1006 §88). Gated on `ads.manage`; audit action `ads.zaraz_connect`. The token must
    reach the zone and be able to READ and EDIT Zaraz on it (proved by reading the zone's Zaraz
    workflow, then a config PUT whose body can never be a config — Cloudflare answers 400 to a token
    with Zaraz Edit and 403 without; nothing is written). The token goes to Vault
    (`secret/orgs/<org>/ads/zaraz/<id>`) before the row is saved and is never stored in the database or
    returned. Connecting a zone again replaces its token. Refusals: `refusal.adsconnect.zaraz.<code>` —
    `tokenShape`, `tokenRejected`, `permissionMissing`, `zoneNotFound`, `rateLimited`, `unavailable`,
    `unexpected`, `vaultUnavailable`.

    Args:
        body (CreateAdsZarazConnectionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsZarazConnectionResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
