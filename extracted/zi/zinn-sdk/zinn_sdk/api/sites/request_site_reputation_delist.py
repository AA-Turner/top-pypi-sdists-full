from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.request_site_reputation_delist_body import RequestSiteReputationDelistBody
from ...models.site_reputation import SiteReputation
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: RequestSiteReputationDelistBody,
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
        "method": "post",
        "url": "/v1/sites/{site_id}/reputation".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> SiteReputation | None:
    if response.status_code == 200:
        response_200 = SiteReputation.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[SiteReputation]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestSiteReputationDelistBody,
    org_id: UUID | Unset = UNSET,
) -> Response[SiteReputation]:
    """Record that you have asked a blocklist to remove this domain

     Stores the moment the customer asked the listing body to remove the domain, so the next checks can
    say whether it worked. It sends nothing to any blocklist.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):
        body (RequestSiteReputationDelistBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteReputation]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestSiteReputationDelistBody,
    org_id: UUID | Unset = UNSET,
) -> SiteReputation | None:
    """Record that you have asked a blocklist to remove this domain

     Stores the moment the customer asked the listing body to remove the domain, so the next checks can
    say whether it worked. It sends nothing to any blocklist.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):
        body (RequestSiteReputationDelistBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteReputation
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestSiteReputationDelistBody,
    org_id: UUID | Unset = UNSET,
) -> Response[SiteReputation]:
    """Record that you have asked a blocklist to remove this domain

     Stores the moment the customer asked the listing body to remove the domain, so the next checks can
    say whether it worked. It sends nothing to any blocklist.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):
        body (RequestSiteReputationDelistBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteReputation]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestSiteReputationDelistBody,
    org_id: UUID | Unset = UNSET,
) -> SiteReputation | None:
    """Record that you have asked a blocklist to remove this domain

     Stores the moment the customer asked the listing body to remove the domain, so the next checks can
    say whether it worked. It sends nothing to any blocklist.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):
        body (RequestSiteReputationDelistBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteReputation
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
