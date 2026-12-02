from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_tracking_hub import AdsTrackingHub
from ...models.error import Error
from ...models.set_ads_tracking_hub_key_body import SetAdsTrackingHubKeyBody
from ...models.set_ads_tracking_hub_key_kind import SetAdsTrackingHubKeyKind
from ...types import UNSET, Response, Unset


def _get_kwargs(
    kind: SetAdsTrackingHubKeyKind,
    *,
    body: SetAdsTrackingHubKeyBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/tracking-hub/keys/{kind}".format(
            kind=quote(str(kind), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsTrackingHub | Error | None:
    if response.status_code == 200:
        response_200 = AdsTrackingHub.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsTrackingHub | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    kind: SetAdsTrackingHubKeyKind,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsTrackingHubKeyBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsTrackingHub | Error]:
    """Store one server-side key (write-only; kept in Vault).

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_key_set`, the kind only). The key is written
    to Vault and never returned, logged or stored in the database; the hub keeps the time it was set and
    its last four characters. `503` when Vault could not be written (nothing is saved; retry). From then
    on the key SENDS the organisation's real outcomes server-side (docs/1006 §122): see `server_sends`
    on the hub for what it really sent.

    Args:
        kind (SetAdsTrackingHubKeyKind):
        org_id (UUID | Unset):
        body (SetAdsTrackingHubKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsTrackingHub | Error]
    """

    kwargs = _get_kwargs(
        kind=kind,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    kind: SetAdsTrackingHubKeyKind,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsTrackingHubKeyBody,
    org_id: UUID | Unset = UNSET,
) -> AdsTrackingHub | Error | None:
    """Store one server-side key (write-only; kept in Vault).

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_key_set`, the kind only). The key is written
    to Vault and never returned, logged or stored in the database; the hub keeps the time it was set and
    its last four characters. `503` when Vault could not be written (nothing is saved; retry). From then
    on the key SENDS the organisation's real outcomes server-side (docs/1006 §122): see `server_sends`
    on the hub for what it really sent.

    Args:
        kind (SetAdsTrackingHubKeyKind):
        org_id (UUID | Unset):
        body (SetAdsTrackingHubKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsTrackingHub | Error
    """

    return sync_detailed(
        kind=kind,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    kind: SetAdsTrackingHubKeyKind,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsTrackingHubKeyBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsTrackingHub | Error]:
    """Store one server-side key (write-only; kept in Vault).

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_key_set`, the kind only). The key is written
    to Vault and never returned, logged or stored in the database; the hub keeps the time it was set and
    its last four characters. `503` when Vault could not be written (nothing is saved; retry). From then
    on the key SENDS the organisation's real outcomes server-side (docs/1006 §122): see `server_sends`
    on the hub for what it really sent.

    Args:
        kind (SetAdsTrackingHubKeyKind):
        org_id (UUID | Unset):
        body (SetAdsTrackingHubKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsTrackingHub | Error]
    """

    kwargs = _get_kwargs(
        kind=kind,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    kind: SetAdsTrackingHubKeyKind,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsTrackingHubKeyBody,
    org_id: UUID | Unset = UNSET,
) -> AdsTrackingHub | Error | None:
    """Store one server-side key (write-only; kept in Vault).

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_key_set`, the kind only). The key is written
    to Vault and never returned, logged or stored in the database; the hub keeps the time it was set and
    its last four characters. `503` when Vault could not be written (nothing is saved; retry). From then
    on the key SENDS the organisation's real outcomes server-side (docs/1006 §122): see `server_sends`
    on the hub for what it really sent.

    Args:
        kind (SetAdsTrackingHubKeyKind):
        org_id (UUID | Unset):
        body (SetAdsTrackingHubKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsTrackingHub | Error
    """

    return (
        await asyncio_detailed(
            kind=kind,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
