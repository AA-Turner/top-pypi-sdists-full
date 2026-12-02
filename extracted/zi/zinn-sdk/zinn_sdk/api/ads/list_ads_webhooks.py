from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_webhooks_response_200 import ListAdsWebhooksResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/webhooks",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsWebhooksResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsWebhooksResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsWebhooksResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListAdsWebhooksResponse200]:
    """The org's webhook endpoints and the Zinn® Ads events each one receives (za-192).

     Gated on `ads.view`. Lists every organisation-level webhook notification connection (created at
    `POST /v1/notification-connections` with `kind: webhook`: HTTPS only, a signing secret we mint,
    verified by a real test POST) with the Zinn® Ads events it is subscribed to. The event shapes are
    this spec's top-level `webhooks` section (`ads.finding.opened`, `ads.change.applied`,
    `ads.alert.started`). Every delivery is signed `X-Zinn-Signature: sha256=<hmac-sha256 over "<X-Zinn-
    Timestamp>.<raw body>">`, carries `X-Zinn-Delivery` (dedupe on it) and `X-Zinn-Event`, is retried 1,
    5, 25, 125 and 625 minutes after a failure and appears in `GET /v1/notification-
    connections/{id}/deliveries`. Read from our own rows (docs/1006 §70).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsWebhooksResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListAdsWebhooksResponse200 | None:
    """The org's webhook endpoints and the Zinn® Ads events each one receives (za-192).

     Gated on `ads.view`. Lists every organisation-level webhook notification connection (created at
    `POST /v1/notification-connections` with `kind: webhook`: HTTPS only, a signing secret we mint,
    verified by a real test POST) with the Zinn® Ads events it is subscribed to. The event shapes are
    this spec's top-level `webhooks` section (`ads.finding.opened`, `ads.change.applied`,
    `ads.alert.started`). Every delivery is signed `X-Zinn-Signature: sha256=<hmac-sha256 over "<X-Zinn-
    Timestamp>.<raw body>">`, carries `X-Zinn-Delivery` (dedupe on it) and `X-Zinn-Event`, is retried 1,
    5, 25, 125 and 625 minutes after a failure and appears in `GET /v1/notification-
    connections/{id}/deliveries`. Read from our own rows (docs/1006 §70).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsWebhooksResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListAdsWebhooksResponse200]:
    """The org's webhook endpoints and the Zinn® Ads events each one receives (za-192).

     Gated on `ads.view`. Lists every organisation-level webhook notification connection (created at
    `POST /v1/notification-connections` with `kind: webhook`: HTTPS only, a signing secret we mint,
    verified by a real test POST) with the Zinn® Ads events it is subscribed to. The event shapes are
    this spec's top-level `webhooks` section (`ads.finding.opened`, `ads.change.applied`,
    `ads.alert.started`). Every delivery is signed `X-Zinn-Signature: sha256=<hmac-sha256 over "<X-Zinn-
    Timestamp>.<raw body>">`, carries `X-Zinn-Delivery` (dedupe on it) and `X-Zinn-Event`, is retried 1,
    5, 25, 125 and 625 minutes after a failure and appears in `GET /v1/notification-
    connections/{id}/deliveries`. Read from our own rows (docs/1006 §70).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsWebhooksResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListAdsWebhooksResponse200 | None:
    """The org's webhook endpoints and the Zinn® Ads events each one receives (za-192).

     Gated on `ads.view`. Lists every organisation-level webhook notification connection (created at
    `POST /v1/notification-connections` with `kind: webhook`: HTTPS only, a signing secret we mint,
    verified by a real test POST) with the Zinn® Ads events it is subscribed to. The event shapes are
    this spec's top-level `webhooks` section (`ads.finding.opened`, `ads.change.applied`,
    `ads.alert.started`). Every delivery is signed `X-Zinn-Signature: sha256=<hmac-sha256 over "<X-Zinn-
    Timestamp>.<raw body>">`, carries `X-Zinn-Delivery` (dedupe on it) and `X-Zinn-Event`, is retried 1,
    5, 25, 125 and 625 minutes after a failure and appears in `GET /v1/notification-
    connections/{id}/deliveries`. Read from our own rows (docs/1006 §70).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsWebhooksResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
