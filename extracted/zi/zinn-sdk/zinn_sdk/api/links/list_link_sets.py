from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_link_sets_response_200 import ListLinkSetsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["include_archived"] = include_archived

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/content/link-sets",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListLinkSetsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListLinkSetsResponse200.from_dict(response.json())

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
) -> Response[Error | ListLinkSetsResponse200]:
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
    include_archived: bool | Unset = UNSET,
) -> Response[Error | ListLinkSetsResponse200]:
    """Your reusable link sets — the URLs you build links to, and the words for each.

     A link set is a named list of destinations and, for each one, every anchor text you want used for
    it. Recipes point at a set rather than carrying their own copy, so a URL that changes changes in one
    place. Gated on `links.view`.

    Each row carries a `distribution`: the resolved share of every (URL, wording) pair, summing to 100.
    That is computed by the **same** function a recipe run uses, so the preview on screen and the links
    actually placed cannot disagree. When the shares cannot be resolved, `distribution` is empty and
    `distribution_error` says why — the two are separate fields because an empty list also means "this
    set has no links", and one value for two facts is not an answer.

    Args:
        org_id (UUID | Unset):
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListLinkSetsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        include_archived=include_archived,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = UNSET,
) -> Error | ListLinkSetsResponse200 | None:
    """Your reusable link sets — the URLs you build links to, and the words for each.

     A link set is a named list of destinations and, for each one, every anchor text you want used for
    it. Recipes point at a set rather than carrying their own copy, so a URL that changes changes in one
    place. Gated on `links.view`.

    Each row carries a `distribution`: the resolved share of every (URL, wording) pair, summing to 100.
    That is computed by the **same** function a recipe run uses, so the preview on screen and the links
    actually placed cannot disagree. When the shares cannot be resolved, `distribution` is empty and
    `distribution_error` says why — the two are separate fields because an empty list also means "this
    set has no links", and one value for two facts is not an answer.

    Args:
        org_id (UUID | Unset):
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListLinkSetsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        include_archived=include_archived,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = UNSET,
) -> Response[Error | ListLinkSetsResponse200]:
    """Your reusable link sets — the URLs you build links to, and the words for each.

     A link set is a named list of destinations and, for each one, every anchor text you want used for
    it. Recipes point at a set rather than carrying their own copy, so a URL that changes changes in one
    place. Gated on `links.view`.

    Each row carries a `distribution`: the resolved share of every (URL, wording) pair, summing to 100.
    That is computed by the **same** function a recipe run uses, so the preview on screen and the links
    actually placed cannot disagree. When the shares cannot be resolved, `distribution` is empty and
    `distribution_error` says why — the two are separate fields because an empty list also means "this
    set has no links", and one value for two facts is not an answer.

    Args:
        org_id (UUID | Unset):
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListLinkSetsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        include_archived=include_archived,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = UNSET,
) -> Error | ListLinkSetsResponse200 | None:
    """Your reusable link sets — the URLs you build links to, and the words for each.

     A link set is a named list of destinations and, for each one, every anchor text you want used for
    it. Recipes point at a set rather than carrying their own copy, so a URL that changes changes in one
    place. Gated on `links.view`.

    Each row carries a `distribution`: the resolved share of every (URL, wording) pair, summing to 100.
    That is computed by the **same** function a recipe run uses, so the preview on screen and the links
    actually placed cannot disagree. When the shares cannot be resolved, `distribution` is empty and
    `distribution_error` says why — the two are separate fields because an empty list also means "this
    set has no links", and one value for two facts is not an answer.

    Args:
        org_id (UUID | Unset):
        include_archived (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListLinkSetsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            include_archived=include_archived,
        )
    ).parsed
