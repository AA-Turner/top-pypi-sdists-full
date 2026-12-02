from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_shield_meta_block_list_response_200 import GetAdsShieldMetaBlockListResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    connection_id: UUID,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_connection_id = str(connection_id)
    params["connection_id"] = json_connection_id

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/shield/meta-block-list",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsShieldMetaBlockListResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsShieldMetaBlockListResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsShieldMetaBlockListResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    connection_id: UUID,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GetAdsShieldMetaBlockListResponse200]:
    """A Meta connection's Zinn-held publisher block list (PLACEGUARD2, za-N18).

     Gated on `ads.view`. The Audience Network publisher URLs the placement guard listed for this Meta
    connection (status `listed`), to upload in Meta's Brand Safety screen as a publisher block list. ⛔
    Zinn® does not apply it: Meta's API takes a block list only as a business-level upload that needs
    the app feature `block_list_management_v2_api_access` and `ads_management`, which our Meta app
    (`ads_read`) does not hold — so `applied_by_zinn` is always false and `why_not_applied` names that.
    404 for an unknown or non-Meta connection.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsShieldMetaBlockListResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    connection_id: UUID,
    org_id: UUID | Unset = UNSET,
) -> Error | GetAdsShieldMetaBlockListResponse200 | None:
    """A Meta connection's Zinn-held publisher block list (PLACEGUARD2, za-N18).

     Gated on `ads.view`. The Audience Network publisher URLs the placement guard listed for this Meta
    connection (status `listed`), to upload in Meta's Brand Safety screen as a publisher block list. ⛔
    Zinn® does not apply it: Meta's API takes a block list only as a business-level upload that needs
    the app feature `block_list_management_v2_api_access` and `ads_management`, which our Meta app
    (`ads_read`) does not hold — so `applied_by_zinn` is always false and `why_not_applied` names that.
    404 for an unknown or non-Meta connection.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsShieldMetaBlockListResponse200
    """

    return sync_detailed(
        client=client,
        connection_id=connection_id,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    connection_id: UUID,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GetAdsShieldMetaBlockListResponse200]:
    """A Meta connection's Zinn-held publisher block list (PLACEGUARD2, za-N18).

     Gated on `ads.view`. The Audience Network publisher URLs the placement guard listed for this Meta
    connection (status `listed`), to upload in Meta's Brand Safety screen as a publisher block list. ⛔
    Zinn® does not apply it: Meta's API takes a block list only as a business-level upload that needs
    the app feature `block_list_management_v2_api_access` and `ads_management`, which our Meta app
    (`ads_read`) does not hold — so `applied_by_zinn` is always false and `why_not_applied` names that.
    404 for an unknown or non-Meta connection.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsShieldMetaBlockListResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    connection_id: UUID,
    org_id: UUID | Unset = UNSET,
) -> Error | GetAdsShieldMetaBlockListResponse200 | None:
    """A Meta connection's Zinn-held publisher block list (PLACEGUARD2, za-N18).

     Gated on `ads.view`. The Audience Network publisher URLs the placement guard listed for this Meta
    connection (status `listed`), to upload in Meta's Brand Safety screen as a publisher block list. ⛔
    Zinn® does not apply it: Meta's API takes a block list only as a business-level upload that needs
    the app feature `block_list_management_v2_api_access` and `ads_management`, which our Meta app
    (`ads_read`) does not hold — so `applied_by_zinn` is always false and `why_not_applied` names that.
    404 for an unknown or non-Meta connection.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsShieldMetaBlockListResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            connection_id=connection_id,
            org_id=org_id,
        )
    ).parsed
