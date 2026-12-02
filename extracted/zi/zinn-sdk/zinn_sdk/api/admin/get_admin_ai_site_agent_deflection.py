from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_site_agent_deflection import AiSiteAgentDeflection
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    days: int | Unset = 30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ai/site-agent/deflection",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiSiteAgentDeflection | Error | None:
    if response.status_code == 200:
        response_200 = AiSiteAgentDeflection.from_dict(response.json())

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
) -> Response[AiSiteAgentDeflection | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[AiSiteAgentDeflection | Error]:
    """How often a pre-ticket check meant no ticket was opened.

     Reports `checks`, `tickets_opened` and `deflected` beside the rate, because a rate alone cannot tell
    "we deflected everything" from "nobody used it" — both render as a reassuring percentage and only
    one is good news.

    `rate` is `null` rather than `0` when there is nothing to divide, and every field is `null` when the
    ledger could not be read: a zero here would be a claim that nothing was deflected, which is a
    different statement from "we could not count".

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentDeflection | Error]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> AiSiteAgentDeflection | Error | None:
    """How often a pre-ticket check meant no ticket was opened.

     Reports `checks`, `tickets_opened` and `deflected` beside the rate, because a rate alone cannot tell
    "we deflected everything" from "nobody used it" — both render as a reassuring percentage and only
    one is good news.

    `rate` is `null` rather than `0` when there is nothing to divide, and every field is `null` when the
    ledger could not be read: a zero here would be a claim that nothing was deflected, which is a
    different statement from "we could not count".

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentDeflection | Error
    """

    return sync_detailed(
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[AiSiteAgentDeflection | Error]:
    """How often a pre-ticket check meant no ticket was opened.

     Reports `checks`, `tickets_opened` and `deflected` beside the rate, because a rate alone cannot tell
    "we deflected everything" from "nobody used it" — both render as a reassuring percentage and only
    one is good news.

    `rate` is `null` rather than `0` when there is nothing to divide, and every field is `null` when the
    ledger could not be read: a zero here would be a claim that nothing was deflected, which is a
    different statement from "we could not count".

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentDeflection | Error]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> AiSiteAgentDeflection | Error | None:
    """How often a pre-ticket check meant no ticket was opened.

     Reports `checks`, `tickets_opened` and `deflected` beside the rate, because a rate alone cannot tell
    "we deflected everything" from "nobody used it" — both render as a reassuring percentage and only
    one is good news.

    `rate` is `null` rather than `0` when there is nothing to divide, and every field is `null` when the
    ledger could not be read: a zero here would be a claim that nothing was deflected, which is a
    different statement from "we could not count".

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentDeflection | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            days=days,
        )
    ).parsed
