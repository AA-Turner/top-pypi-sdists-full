from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_site_choices import ComputeServerSiteChoices
from ...models.error import Error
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
        "url": "/v1/compute/server-sites",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerSiteChoices | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerSiteChoices.from_dict(response.json())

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
) -> Response[ComputeServerSiteChoices | Error]:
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
) -> Response[ComputeServerSiteChoices | Error]:
    """Your servers that can host websites, with how many sites each one holds.

     The deploy screen's "Your servers" group (cloud panel L1, docs/1146 §3.3): every server of the
    organisation (or, with `org_id`, of one organisation in the caller's scope) that the platform
    manages as a website host, its site count, and `can_deploy` (false while the server is not running).
    No live capacity reading here: the server's `listComputeServerSites` answers whether one more site
    fits. Requires `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerSiteChoices | Error]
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
) -> ComputeServerSiteChoices | Error | None:
    """Your servers that can host websites, with how many sites each one holds.

     The deploy screen's "Your servers" group (cloud panel L1, docs/1146 §3.3): every server of the
    organisation (or, with `org_id`, of one organisation in the caller's scope) that the platform
    manages as a website host, its site count, and `can_deploy` (false while the server is not running).
    No live capacity reading here: the server's `listComputeServerSites` answers whether one more site
    fits. Requires `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerSiteChoices | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeServerSiteChoices | Error]:
    """Your servers that can host websites, with how many sites each one holds.

     The deploy screen's "Your servers" group (cloud panel L1, docs/1146 §3.3): every server of the
    organisation (or, with `org_id`, of one organisation in the caller's scope) that the platform
    manages as a website host, its site count, and `can_deploy` (false while the server is not running).
    No live capacity reading here: the server's `listComputeServerSites` answers whether one more site
    fits. Requires `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerSiteChoices | Error]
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
) -> ComputeServerSiteChoices | Error | None:
    """Your servers that can host websites, with how many sites each one holds.

     The deploy screen's "Your servers" group (cloud panel L1, docs/1146 §3.3): every server of the
    organisation (or, with `org_id`, of one organisation in the caller's scope) that the platform
    manages as a website host, its site count, and `can_deploy` (false while the server is not running).
    No live capacity reading here: the server's `listComputeServerSites` answers whether one more site
    fits. Requires `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerSiteChoices | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
