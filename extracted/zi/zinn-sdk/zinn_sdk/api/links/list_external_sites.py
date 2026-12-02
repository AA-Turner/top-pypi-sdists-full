from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_external_sites_response_200 import ListExternalSitesResponse200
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
        "url": "/v1/content/external-sites",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListExternalSitesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListExternalSitesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListExternalSitesResponse200]:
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
) -> Response[Error | ListExternalSitesResponse200]:
    """WordPress sites you connected that we do not host.

     Sites on somebody else's hosting that you have connected so we can publish to them. They appear in
    your Sites list badged **External** and they consume no hosting allowance. Gated on `links.view`.

    Each row carries its `backup` state, so a screen listing a customer's external estate does not have
    to ask `GET /v1/sites/{siteId}/external-backup` once per row.

    ⛔ This description said an external site has *"no server, backup or SSH controls"* until 2026-09-09.
    That was true when it was written on 2026-08-22 and the owner ruled the opposite into existence six
    days later: backups for sites we do not host are a shipped, priced product (three tiers,
    `external_backups`). A UI deciding what to render from this sentence would have hidden a feature the
    customer is paying for.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListExternalSitesResponse200]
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
) -> Error | ListExternalSitesResponse200 | None:
    """WordPress sites you connected that we do not host.

     Sites on somebody else's hosting that you have connected so we can publish to them. They appear in
    your Sites list badged **External** and they consume no hosting allowance. Gated on `links.view`.

    Each row carries its `backup` state, so a screen listing a customer's external estate does not have
    to ask `GET /v1/sites/{siteId}/external-backup` once per row.

    ⛔ This description said an external site has *"no server, backup or SSH controls"* until 2026-09-09.
    That was true when it was written on 2026-08-22 and the owner ruled the opposite into existence six
    days later: backups for sites we do not host are a shipped, priced product (three tiers,
    `external_backups`). A UI deciding what to render from this sentence would have hidden a feature the
    customer is paying for.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListExternalSitesResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListExternalSitesResponse200]:
    """WordPress sites you connected that we do not host.

     Sites on somebody else's hosting that you have connected so we can publish to them. They appear in
    your Sites list badged **External** and they consume no hosting allowance. Gated on `links.view`.

    Each row carries its `backup` state, so a screen listing a customer's external estate does not have
    to ask `GET /v1/sites/{siteId}/external-backup` once per row.

    ⛔ This description said an external site has *"no server, backup or SSH controls"* until 2026-09-09.
    That was true when it was written on 2026-08-22 and the owner ruled the opposite into existence six
    days later: backups for sites we do not host are a shipped, priced product (three tiers,
    `external_backups`). A UI deciding what to render from this sentence would have hidden a feature the
    customer is paying for.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListExternalSitesResponse200]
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
) -> Error | ListExternalSitesResponse200 | None:
    """WordPress sites you connected that we do not host.

     Sites on somebody else's hosting that you have connected so we can publish to them. They appear in
    your Sites list badged **External** and they consume no hosting allowance. Gated on `links.view`.

    Each row carries its `backup` state, so a screen listing a customer's external estate does not have
    to ask `GET /v1/sites/{siteId}/external-backup` once per row.

    ⛔ This description said an external site has *"no server, backup or SSH controls"* until 2026-09-09.
    That was true when it was written on 2026-08-22 and the owner ruled the opposite into existence six
    days later: backups for sites we do not host are a shipped, priced product (three tiers,
    `external_backups`). A UI deciding what to render from this sentence would have hidden a feature the
    customer is paying for.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListExternalSitesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
