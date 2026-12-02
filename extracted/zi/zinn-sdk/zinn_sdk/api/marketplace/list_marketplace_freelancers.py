from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_marketplace_freelancers_kind import ListMarketplaceFreelancersKind
from ...models.list_marketplace_freelancers_response_200 import ListMarketplaceFreelancersResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
    skill: str | Unset = UNSET,
    kind: ListMarketplaceFreelancersKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params["skill"] = skill

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/freelancers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ListMarketplaceFreelancersResponse200 | None:
    if response.status_code == 200:
        response_200 = ListMarketplaceFreelancersResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ListMarketplaceFreelancersResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    skill: str | Unset = UNSET,
    kind: ListMarketplaceFreelancersKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Response[ListMarketplaceFreelancersResponse200]:
    """The freelancer directory — published profiles of approved Zinner® sellers.

     s1006 (Q60), docs/10 §3d. Anonymous and read-only. Only profiles the freelancer published, and only
    while their Zinner® account is approved — a suspended seller disappears from the directory at once.
    Held for 60 seconds.

    Args:
        q (str | Unset):
        skill (str | Unset):
        kind (ListMarketplaceFreelancersKind | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListMarketplaceFreelancersResponse200]
    """

    kwargs = _get_kwargs(
        q=q,
        skill=skill,
        kind=kind,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    skill: str | Unset = UNSET,
    kind: ListMarketplaceFreelancersKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> ListMarketplaceFreelancersResponse200 | None:
    """The freelancer directory — published profiles of approved Zinner® sellers.

     s1006 (Q60), docs/10 §3d. Anonymous and read-only. Only profiles the freelancer published, and only
    while their Zinner® account is approved — a suspended seller disappears from the directory at once.
    Held for 60 seconds.

    Args:
        q (str | Unset):
        skill (str | Unset):
        kind (ListMarketplaceFreelancersKind | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListMarketplaceFreelancersResponse200
    """

    return sync_detailed(
        client=client,
        q=q,
        skill=skill,
        kind=kind,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    skill: str | Unset = UNSET,
    kind: ListMarketplaceFreelancersKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Response[ListMarketplaceFreelancersResponse200]:
    """The freelancer directory — published profiles of approved Zinner® sellers.

     s1006 (Q60), docs/10 §3d. Anonymous and read-only. Only profiles the freelancer published, and only
    while their Zinner® account is approved — a suspended seller disappears from the directory at once.
    Held for 60 seconds.

    Args:
        q (str | Unset):
        skill (str | Unset):
        kind (ListMarketplaceFreelancersKind | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListMarketplaceFreelancersResponse200]
    """

    kwargs = _get_kwargs(
        q=q,
        skill=skill,
        kind=kind,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    skill: str | Unset = UNSET,
    kind: ListMarketplaceFreelancersKind | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> ListMarketplaceFreelancersResponse200 | None:
    """The freelancer directory — published profiles of approved Zinner® sellers.

     s1006 (Q60), docs/10 §3d. Anonymous and read-only. Only profiles the freelancer published, and only
    while their Zinner® account is approved — a suspended seller disappears from the directory at once.
    Held for 60 seconds.

    Args:
        q (str | Unset):
        skill (str | Unset):
        kind (ListMarketplaceFreelancersKind | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListMarketplaceFreelancersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            skill=skill,
            kind=kind,
            cursor=cursor,
        )
    ).parsed
