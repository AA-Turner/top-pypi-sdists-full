from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_ads_tracking_hub_key_kind import DeleteAdsTrackingHubKeyKind
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    kind: DeleteAdsTrackingHubKeyKind,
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
        "method": "delete",
        "url": "/v1/ads/tracking-hub/keys/{kind}".format(
            kind=quote(str(kind), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    kind: DeleteAdsTrackingHubKeyKind,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | Error]:
    """Remove one server-side key from Vault and from the hub.

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_key_removed`). The record is removed only
    after Vault confirmed the delete. Removing a key that is not set is a `204`.

    Args:
        kind (DeleteAdsTrackingHubKeyKind):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        kind=kind,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    kind: DeleteAdsTrackingHubKeyKind,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Any | Error | None:
    """Remove one server-side key from Vault and from the hub.

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_key_removed`). The record is removed only
    after Vault confirmed the delete. Removing a key that is not set is a `204`.

    Args:
        kind (DeleteAdsTrackingHubKeyKind):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        kind=kind,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    kind: DeleteAdsTrackingHubKeyKind,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | Error]:
    """Remove one server-side key from Vault and from the hub.

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_key_removed`). The record is removed only
    after Vault confirmed the delete. Removing a key that is not set is a `204`.

    Args:
        kind (DeleteAdsTrackingHubKeyKind):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        kind=kind,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    kind: DeleteAdsTrackingHubKeyKind,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Any | Error | None:
    """Remove one server-side key from Vault and from the hub.

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_key_removed`). The record is removed only
    after Vault confirmed the delete. Removing a key that is not set is a `204`.

    Args:
        kind (DeleteAdsTrackingHubKeyKind):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            kind=kind,
            client=client,
            org_id=org_id,
        )
    ).parsed
