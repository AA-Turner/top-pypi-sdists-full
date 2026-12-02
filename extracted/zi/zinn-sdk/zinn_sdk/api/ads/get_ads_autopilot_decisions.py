from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_autopilot_decisions import AdsAutopilotDecisions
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
        "url": "/v1/ads/autopilot-decisions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsAutopilotDecisions | Error | None:
    if response.status_code == 200:
        response_200 = AdsAutopilotDecisions.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsAutopilotDecisions | Error]:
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
) -> Response[AdsAutopilotDecisions | Error]:
    """The organisation's autopilot decisions — pinned and held campaigns, protected keywords.

     Gated on `ads.view` (za-166, docs/1006 §77). One record per organisation; every automatic change
    (auto-raise, budget shift, waste-term and conflict negatives, poor-keyword pauses, new-country
    campaigns, ad fixes, the tidy) is checked against it at the write gate. `held_back` lists the latest
    automatic changes it held back ("what would I have done"), newest first; `held_back_total` counts
    every one.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAutopilotDecisions | Error]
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
) -> AdsAutopilotDecisions | Error | None:
    """The organisation's autopilot decisions — pinned and held campaigns, protected keywords.

     Gated on `ads.view` (za-166, docs/1006 §77). One record per organisation; every automatic change
    (auto-raise, budget shift, waste-term and conflict negatives, poor-keyword pauses, new-country
    campaigns, ad fixes, the tidy) is checked against it at the write gate. `held_back` lists the latest
    automatic changes it held back ("what would I have done"), newest first; `held_back_total` counts
    every one.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAutopilotDecisions | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsAutopilotDecisions | Error]:
    """The organisation's autopilot decisions — pinned and held campaigns, protected keywords.

     Gated on `ads.view` (za-166, docs/1006 §77). One record per organisation; every automatic change
    (auto-raise, budget shift, waste-term and conflict negatives, poor-keyword pauses, new-country
    campaigns, ad fixes, the tidy) is checked against it at the write gate. `held_back` lists the latest
    automatic changes it held back ("what would I have done"), newest first; `held_back_total` counts
    every one.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAutopilotDecisions | Error]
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
) -> AdsAutopilotDecisions | Error | None:
    """The organisation's autopilot decisions — pinned and held campaigns, protected keywords.

     Gated on `ads.view` (za-166, docs/1006 §77). One record per organisation; every automatic change
    (auto-raise, budget shift, waste-term and conflict negatives, poor-keyword pauses, new-country
    campaigns, ad fixes, the tidy) is checked against it at the write gate. `held_back` lists the latest
    automatic changes it held back ("what would I have done"), newest first; `held_back_total` counts
    every one.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAutopilotDecisions | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
