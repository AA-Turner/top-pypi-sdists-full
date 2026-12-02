from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_move_eligibility import AiMoveEligibility
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/migrations/ai-move/eligibility",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiMoveEligibility | Error | None:
    if response.status_code == 200:
        response_200 = AiMoveEligibility.from_dict(response.json())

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
) -> Response[AiMoveEligibility | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiMoveEligibility | Error]:
    """May this organisation have a free AI Move, and if not, why not.

     AI Move is free and unlimited on paid plans (owner ruling 2026-10-21). A trial gets self-service
    plus an upgrade prompt: `reason` is `trial`. Other reasons: `not_offered` (not launched to this
    account yet), `no_plan`, `not_in_good_standing`. Name the organisation with `X-Zinn-Org` when you
    belong to more than one. Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMoveEligibility | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AiMoveEligibility | Error | None:
    """May this organisation have a free AI Move, and if not, why not.

     AI Move is free and unlimited on paid plans (owner ruling 2026-10-21). A trial gets self-service
    plus an upgrade prompt: `reason` is `trial`. Other reasons: `not_offered` (not launched to this
    account yet), `no_plan`, `not_in_good_standing`. Name the organisation with `X-Zinn-Org` when you
    belong to more than one. Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMoveEligibility | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiMoveEligibility | Error]:
    """May this organisation have a free AI Move, and if not, why not.

     AI Move is free and unlimited on paid plans (owner ruling 2026-10-21). A trial gets self-service
    plus an upgrade prompt: `reason` is `trial`. Other reasons: `not_offered` (not launched to this
    account yet), `no_plan`, `not_in_good_standing`. Name the organisation with `X-Zinn-Org` when you
    belong to more than one. Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMoveEligibility | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AiMoveEligibility | Error | None:
    """May this organisation have a free AI Move, and if not, why not.

     AI Move is free and unlimited on paid plans (owner ruling 2026-10-21). A trial gets self-service
    plus an upgrade prompt: `reason` is `trial`. Other reasons: `not_offered` (not launched to this
    account yet), `no_plan`, `not_in_good_standing`. Name the organisation with `X-Zinn-Org` when you
    belong to more than one. Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMoveEligibility | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
