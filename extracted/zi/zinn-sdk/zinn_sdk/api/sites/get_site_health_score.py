from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.site_health_score import SiteHealthScore
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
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
        "url": "/v1/sites/{site_id}/health-score".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> SiteHealthScore | None:
    if response.status_code == 200:
        response_200 = SiteHealthScore.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[SiteHealthScore]:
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
    org_id: UUID | Unset = UNSET,
) -> Response[SiteHealthScore]:
    """How healthy is this site, 0 to 100?

     One score for any site type, built only from facts we measured: errors (40 points), security scan
    (40) and backups (20). A fact nobody measured is left out and reported with `counted: false`, never
    scored as zero; with nothing measured `score` is null.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteHealthScore]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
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
    org_id: UUID | Unset = UNSET,
) -> SiteHealthScore | None:
    """How healthy is this site, 0 to 100?

     One score for any site type, built only from facts we measured: errors (40 points), security scan
    (40) and backups (20). A fact nobody measured is left out and reported with `counted: false`, never
    scored as zero; with nothing measured `score` is null.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteHealthScore
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[SiteHealthScore]:
    """How healthy is this site, 0 to 100?

     One score for any site type, built only from facts we measured: errors (40 points), security scan
    (40) and backups (20). A fact nobody measured is left out and reported with `counted: false`, never
    scored as zero; with nothing measured `score` is null.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteHealthScore]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> SiteHealthScore | None:
    """How healthy is this site, 0 to 100?

     One score for any site type, built only from facts we measured: errors (40 points), security scan
    (40) and backups (20). A fact nobody measured is left out and reported with `counted: false`, never
    scored as zero; with nothing measured `score` is null.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteHealthScore
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
