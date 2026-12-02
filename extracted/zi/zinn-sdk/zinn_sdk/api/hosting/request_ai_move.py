from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_move import AiMove
from ...models.ai_move_intake import AiMoveIntake
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AiMoveIntake,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/migrations/ai-moves",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AiMove | Error | None:
    if response.status_code == 201:
        response_201 = AiMove.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AiMove | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiMoveIntake,
) -> Response[AiMove | Error]:
    """Ask our AI to move a site here — free, overseen by our team.

     The intake. The access given (`access`) is written straight to Vault and never stored, logged or
    returned; the request keeps only which kinds of access were given and the host each points at. A $0
    `managed_migration` purchase keeps the SLA, and a support ticket is opened for the customer and
    linked both ways — every step the AI takes is posted there. **Refused with 403 unless eligible**
    (`getAiMoveEligibility`): a trial is refused with `ai_move_trial`. With no `site_id` the move
    creates the site, which needs `sites.create`. With `site_id` the move goes OVER that site: when it
    has ever served anything, `replace_confirmation` (its domain, typed) is required and checked here
    (`422` `replace_not_confirmed` / `replace_confirmation_mismatch`), the site is backed up before the
    copy writes, and it can be restored for 30 days. Requires `hosting.import.manage`.

    Args:
        body (AiMoveIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMove | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AiMoveIntake,
) -> AiMove | Error | None:
    """Ask our AI to move a site here — free, overseen by our team.

     The intake. The access given (`access`) is written straight to Vault and never stored, logged or
    returned; the request keeps only which kinds of access were given and the host each points at. A $0
    `managed_migration` purchase keeps the SLA, and a support ticket is opened for the customer and
    linked both ways — every step the AI takes is posted there. **Refused with 403 unless eligible**
    (`getAiMoveEligibility`): a trial is refused with `ai_move_trial`. With no `site_id` the move
    creates the site, which needs `sites.create`. With `site_id` the move goes OVER that site: when it
    has ever served anything, `replace_confirmation` (its domain, typed) is required and checked here
    (`422` `replace_not_confirmed` / `replace_confirmation_mismatch`), the site is backed up before the
    copy writes, and it can be restored for 30 days. Requires `hosting.import.manage`.

    Args:
        body (AiMoveIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMove | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiMoveIntake,
) -> Response[AiMove | Error]:
    """Ask our AI to move a site here — free, overseen by our team.

     The intake. The access given (`access`) is written straight to Vault and never stored, logged or
    returned; the request keeps only which kinds of access were given and the host each points at. A $0
    `managed_migration` purchase keeps the SLA, and a support ticket is opened for the customer and
    linked both ways — every step the AI takes is posted there. **Refused with 403 unless eligible**
    (`getAiMoveEligibility`): a trial is refused with `ai_move_trial`. With no `site_id` the move
    creates the site, which needs `sites.create`. With `site_id` the move goes OVER that site: when it
    has ever served anything, `replace_confirmation` (its domain, typed) is required and checked here
    (`422` `replace_not_confirmed` / `replace_confirmation_mismatch`), the site is backed up before the
    copy writes, and it can be restored for 30 days. Requires `hosting.import.manage`.

    Args:
        body (AiMoveIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMove | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AiMoveIntake,
) -> AiMove | Error | None:
    """Ask our AI to move a site here — free, overseen by our team.

     The intake. The access given (`access`) is written straight to Vault and never stored, logged or
    returned; the request keeps only which kinds of access were given and the host each points at. A $0
    `managed_migration` purchase keeps the SLA, and a support ticket is opened for the customer and
    linked both ways — every step the AI takes is posted there. **Refused with 403 unless eligible**
    (`getAiMoveEligibility`): a trial is refused with `ai_move_trial`. With no `site_id` the move
    creates the site, which needs `sites.create`. With `site_id` the move goes OVER that site: when it
    has ever served anything, `replace_confirmation` (its domain, typed) is required and checked here
    (`422` `replace_not_confirmed` / `replace_confirmation_mismatch`), the site is backed up before the
    copy writes, and it can be restored for 30 days. Requires `hosting.import.manage`.

    Args:
        body (AiMoveIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMove | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
