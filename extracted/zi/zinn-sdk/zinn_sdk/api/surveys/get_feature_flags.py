from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.feature_flags_response import FeatureFlagsResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["org_id"] = org_id

    params["distinct_id"] = distinct_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/feature-flags",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FeatureFlagsResponse | None:
    if response.status_code == 200:
        response_200 = FeatureFlagsResponse.from_dict(response.json())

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
) -> Response[Error | FeatureFlagsResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
) -> Response[Error | FeatureFlagsResponse]:
    """Every feature flag that is ON for this person in this organisation.

     Evaluated by the engine rather than in the browser, so an ad-blocker cannot switch off whatever
    every flag gates, and so the product and the API cannot disagree about what a customer is entitled
    to see. A boolean flag answers `true`; an experiment answers its variant name.

    ⛔ `available: false` is NOT `flags: {}`. An empty map and "every flag is off" are the same value,
    and every consumer reads a missing key as off — so a rate-limited vendor would quietly switch off
    whatever every flag gates. The client keeps its last answer on `available: false`. Requires
    `org.read`.

    Args:
        org_id (str | Unset):
        distinct_id (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FeatureFlagsResponse]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        distinct_id=distinct_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
) -> Error | FeatureFlagsResponse | None:
    """Every feature flag that is ON for this person in this organisation.

     Evaluated by the engine rather than in the browser, so an ad-blocker cannot switch off whatever
    every flag gates, and so the product and the API cannot disagree about what a customer is entitled
    to see. A boolean flag answers `true`; an experiment answers its variant name.

    ⛔ `available: false` is NOT `flags: {}`. An empty map and "every flag is off" are the same value,
    and every consumer reads a missing key as off — so a rate-limited vendor would quietly switch off
    whatever every flag gates. The client keeps its last answer on `available: false`. Requires
    `org.read`.

    Args:
        org_id (str | Unset):
        distinct_id (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FeatureFlagsResponse
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        distinct_id=distinct_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
) -> Response[Error | FeatureFlagsResponse]:
    """Every feature flag that is ON for this person in this organisation.

     Evaluated by the engine rather than in the browser, so an ad-blocker cannot switch off whatever
    every flag gates, and so the product and the API cannot disagree about what a customer is entitled
    to see. A boolean flag answers `true`; an experiment answers its variant name.

    ⛔ `available: false` is NOT `flags: {}`. An empty map and "every flag is off" are the same value,
    and every consumer reads a missing key as off — so a rate-limited vendor would quietly switch off
    whatever every flag gates. The client keeps its last answer on `available: false`. Requires
    `org.read`.

    Args:
        org_id (str | Unset):
        distinct_id (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FeatureFlagsResponse]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        distinct_id=distinct_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
) -> Error | FeatureFlagsResponse | None:
    """Every feature flag that is ON for this person in this organisation.

     Evaluated by the engine rather than in the browser, so an ad-blocker cannot switch off whatever
    every flag gates, and so the product and the API cannot disagree about what a customer is entitled
    to see. A boolean flag answers `true`; an experiment answers its variant name.

    ⛔ `available: false` is NOT `flags: {}`. An empty map and "every flag is off" are the same value,
    and every consumer reads a missing key as off — so a rate-limited vendor would quietly switch off
    whatever every flag gates. The client keeps its last answer on `available: false`. Requires
    `org.read`.

    Args:
        org_id (str | Unset):
        distinct_id (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FeatureFlagsResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            distinct_id=distinct_id,
        )
    ).parsed
