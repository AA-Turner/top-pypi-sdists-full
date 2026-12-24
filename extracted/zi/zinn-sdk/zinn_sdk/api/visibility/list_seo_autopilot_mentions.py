from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_seo_autopilot_mentions_state import ListSeoAutopilotMentionsState
from ...models.seo_autopilot_mention_list import SeoAutopilotMentionList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListSeoAutopilotMentionsState | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/mentions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotMentionList | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotMentionList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotMentionList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListSeoAutopilotMentionsState | Unset = UNSET,
) -> Response[Error | SeoAutopilotMentionList]:
    """The organisation's drafted forum answers to copy, post and paste back.

     The SEO Autopilot finds a live thread that asks what the brand's page answers and drafts a helpful
    answer that says who wrote it. Forums forbid automated posting, so a person posts it under their own
    account. `state` is `queued` (default, waiting to be posted), `posted` (being checked) or `verified`
    (counted). Oldest first; first 200; `total` counts all. Spends nothing.

    Args:
        state (ListSeoAutopilotMentionsState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotMentionList]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListSeoAutopilotMentionsState | Unset = UNSET,
) -> Error | SeoAutopilotMentionList | None:
    """The organisation's drafted forum answers to copy, post and paste back.

     The SEO Autopilot finds a live thread that asks what the brand's page answers and drafts a helpful
    answer that says who wrote it. Forums forbid automated posting, so a person posts it under their own
    account. `state` is `queued` (default, waiting to be posted), `posted` (being checked) or `verified`
    (counted). Oldest first; first 200; `total` counts all. Spends nothing.

    Args:
        state (ListSeoAutopilotMentionsState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotMentionList
    """

    return sync_detailed(
        client=client,
        state=state,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListSeoAutopilotMentionsState | Unset = UNSET,
) -> Response[Error | SeoAutopilotMentionList]:
    """The organisation's drafted forum answers to copy, post and paste back.

     The SEO Autopilot finds a live thread that asks what the brand's page answers and drafts a helpful
    answer that says who wrote it. Forums forbid automated posting, so a person posts it under their own
    account. `state` is `queued` (default, waiting to be posted), `posted` (being checked) or `verified`
    (counted). Oldest first; first 200; `total` counts all. Spends nothing.

    Args:
        state (ListSeoAutopilotMentionsState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotMentionList]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListSeoAutopilotMentionsState | Unset = UNSET,
) -> Error | SeoAutopilotMentionList | None:
    """The organisation's drafted forum answers to copy, post and paste back.

     The SEO Autopilot finds a live thread that asks what the brand's page answers and drafts a helpful
    answer that says who wrote it. Forums forbid automated posting, so a person posts it under their own
    account. `state` is `queued` (default, waiting to be posted), `posted` (being checked) or `verified`
    (counted). Oldest first; first 200; `total` counts all. Spends nothing.

    Args:
        state (ListSeoAutopilotMentionsState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotMentionList
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
        )
    ).parsed
