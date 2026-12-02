from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_store_campaign_opt_outs_response_200 import ListStoreCampaignOptOutsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    after: list[str] | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_after: list[str] | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = after

    params["after"] = json_after

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/store-connect/campaigns/opt-outs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListStoreCampaignOptOutsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListStoreCampaignOptOutsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListStoreCampaignOptOutsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    after: list[str] | Unset = UNSET,
) -> Response[Error | ListStoreCampaignOptOutsResponse200]:
    """The Zinn® Campaigns WordPress plugin pulls the opt-outs of every list fed from its site.

     Store token only (`Authorization: Bearer zou_…`). Opt-outs flow back by the site PULLING them: the
    read-only database login a site source uses never writes (docs/1052 §14). Only site sources of the
    token's own org whose site's primary domain is the store's host are read; a paused source still
    answers (pausing stops the import, never consent). One page per source: an unsubscribed member of
    the source's list, or a contact suppressed everywhere (unsubscribed, bounced, complained). Keep
    calling, passing each source's `cursor` back, while any source returns a non-null `next`; nothing is
    capped. A cursor that cannot be read restarts that source from the beginning.

    Args:
        after (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListStoreCampaignOptOutsResponse200]
    """

    kwargs = _get_kwargs(
        after=after,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    after: list[str] | Unset = UNSET,
) -> Error | ListStoreCampaignOptOutsResponse200 | None:
    """The Zinn® Campaigns WordPress plugin pulls the opt-outs of every list fed from its site.

     Store token only (`Authorization: Bearer zou_…`). Opt-outs flow back by the site PULLING them: the
    read-only database login a site source uses never writes (docs/1052 §14). Only site sources of the
    token's own org whose site's primary domain is the store's host are read; a paused source still
    answers (pausing stops the import, never consent). One page per source: an unsubscribed member of
    the source's list, or a contact suppressed everywhere (unsubscribed, bounced, complained). Keep
    calling, passing each source's `cursor` back, while any source returns a non-null `next`; nothing is
    capped. A cursor that cannot be read restarts that source from the beginning.

    Args:
        after (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListStoreCampaignOptOutsResponse200
    """

    return sync_detailed(
        client=client,
        after=after,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    after: list[str] | Unset = UNSET,
) -> Response[Error | ListStoreCampaignOptOutsResponse200]:
    """The Zinn® Campaigns WordPress plugin pulls the opt-outs of every list fed from its site.

     Store token only (`Authorization: Bearer zou_…`). Opt-outs flow back by the site PULLING them: the
    read-only database login a site source uses never writes (docs/1052 §14). Only site sources of the
    token's own org whose site's primary domain is the store's host are read; a paused source still
    answers (pausing stops the import, never consent). One page per source: an unsubscribed member of
    the source's list, or a contact suppressed everywhere (unsubscribed, bounced, complained). Keep
    calling, passing each source's `cursor` back, while any source returns a non-null `next`; nothing is
    capped. A cursor that cannot be read restarts that source from the beginning.

    Args:
        after (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListStoreCampaignOptOutsResponse200]
    """

    kwargs = _get_kwargs(
        after=after,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    after: list[str] | Unset = UNSET,
) -> Error | ListStoreCampaignOptOutsResponse200 | None:
    """The Zinn® Campaigns WordPress plugin pulls the opt-outs of every list fed from its site.

     Store token only (`Authorization: Bearer zou_…`). Opt-outs flow back by the site PULLING them: the
    read-only database login a site source uses never writes (docs/1052 §14). Only site sources of the
    token's own org whose site's primary domain is the store's host are read; a paused source still
    answers (pausing stops the import, never consent). One page per source: an unsubscribed member of
    the source's list, or a contact suppressed everywhere (unsubscribed, bounced, complained). Keep
    calling, passing each source's `cursor` back, while any source returns a non-null `next`; nothing is
    capped. A cursor that cannot be read restarts that source from the beginning.

    Args:
        after (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListStoreCampaignOptOutsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            after=after,
        )
    ).parsed
