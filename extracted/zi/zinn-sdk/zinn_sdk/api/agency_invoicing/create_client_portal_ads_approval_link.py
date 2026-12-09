from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_client_portal_ads_approval_link_body import CreateClientPortalAdsApprovalLinkBody
from ...models.create_client_portal_ads_approval_link_response_201 import CreateClientPortalAdsApprovalLinkResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: CreateClientPortalAdsApprovalLinkBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-portal/ads-approval-link",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | CreateClientPortalAdsApprovalLinkResponse201 | None:
    if response.status_code == 201:
        response_201 = CreateClientPortalAdsApprovalLinkResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 403:
        response_403 = cast(Any, None)
        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | CreateClientPortalAdsApprovalLinkResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateClientPortalAdsApprovalLinkBody,
) -> Response[Any | CreateClientPortalAdsApprovalLinkResponse201]:
    """Open the existing ads approval page for one of the caller's own orgs.

     Mints a 7-day link on the existing client ads approval portal (the same token page an agency sends);
    not a second approval flow. The org must be one the caller holds `billing.view` in, otherwise 403.
    Audit-logged.

    Args:
        body (CreateClientPortalAdsApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CreateClientPortalAdsApprovalLinkResponse201]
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
    body: CreateClientPortalAdsApprovalLinkBody,
) -> Any | CreateClientPortalAdsApprovalLinkResponse201 | None:
    """Open the existing ads approval page for one of the caller's own orgs.

     Mints a 7-day link on the existing client ads approval portal (the same token page an agency sends);
    not a second approval flow. The org must be one the caller holds `billing.view` in, otherwise 403.
    Audit-logged.

    Args:
        body (CreateClientPortalAdsApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CreateClientPortalAdsApprovalLinkResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateClientPortalAdsApprovalLinkBody,
) -> Response[Any | CreateClientPortalAdsApprovalLinkResponse201]:
    """Open the existing ads approval page for one of the caller's own orgs.

     Mints a 7-day link on the existing client ads approval portal (the same token page an agency sends);
    not a second approval flow. The org must be one the caller holds `billing.view` in, otherwise 403.
    Audit-logged.

    Args:
        body (CreateClientPortalAdsApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CreateClientPortalAdsApprovalLinkResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateClientPortalAdsApprovalLinkBody,
) -> Any | CreateClientPortalAdsApprovalLinkResponse201 | None:
    """Open the existing ads approval page for one of the caller's own orgs.

     Mints a 7-day link on the existing client ads approval portal (the same token page an agency sends);
    not a second approval flow. The org must be one the caller holds `billing.view` in, otherwise 403.
    Audit-logged.

    Args:
        body (CreateClientPortalAdsApprovalLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CreateClientPortalAdsApprovalLinkResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
