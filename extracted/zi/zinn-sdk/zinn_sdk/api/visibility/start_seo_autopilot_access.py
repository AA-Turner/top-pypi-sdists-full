from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_seo_autopilot_access_platform import StartSeoAutopilotAccessPlatform
from ...models.start_seo_autopilot_access_response_201 import StartSeoAutopilotAccessResponse201
from ...types import Response


def _get_kwargs(
    brand_id: UUID,
    platform: StartSeoAutopilotAccessPlatform,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-autopilot/brands/{brand_id}/access/{platform}".format(
            brand_id=quote(str(brand_id), safe=""),
            platform=quote(str(platform), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartSeoAutopilotAccessResponse201 | None:
    if response.status_code == 201:
        response_201 = StartSeoAutopilotAccessResponse201.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StartSeoAutopilotAccessResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    brand_id: UUID,
    platform: StartSeoAutopilotAccessPlatform,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StartSeoAutopilotAccessResponse201]:
    """Start handing one platform to our team (opens its to-do item).

     Opens (idempotently) the platform's "Your to-do" item (`accept_manager_invite`, with the address,
    role and the platform's invite page in `instructions`). The customer adds us on the platform, then
    presses Done on the item (`POST /v1/seo-autopilot/checklist/{itemId}/done`); it waits as `submitted`
    until our team accepts the invite. Chased on the to-do cadence. `422 platform_not_offered` for an
    unknown platform or one with no identity. Audit-logged.

    Args:
        brand_id (UUID):
        platform (StartSeoAutopilotAccessPlatform):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartSeoAutopilotAccessResponse201]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
        platform=platform,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    brand_id: UUID,
    platform: StartSeoAutopilotAccessPlatform,
    *,
    client: AuthenticatedClient | Client,
) -> Error | StartSeoAutopilotAccessResponse201 | None:
    """Start handing one platform to our team (opens its to-do item).

     Opens (idempotently) the platform's "Your to-do" item (`accept_manager_invite`, with the address,
    role and the platform's invite page in `instructions`). The customer adds us on the platform, then
    presses Done on the item (`POST /v1/seo-autopilot/checklist/{itemId}/done`); it waits as `submitted`
    until our team accepts the invite. Chased on the to-do cadence. `422 platform_not_offered` for an
    unknown platform or one with no identity. Audit-logged.

    Args:
        brand_id (UUID):
        platform (StartSeoAutopilotAccessPlatform):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartSeoAutopilotAccessResponse201
    """

    return sync_detailed(
        brand_id=brand_id,
        platform=platform,
        client=client,
    ).parsed


async def asyncio_detailed(
    brand_id: UUID,
    platform: StartSeoAutopilotAccessPlatform,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StartSeoAutopilotAccessResponse201]:
    """Start handing one platform to our team (opens its to-do item).

     Opens (idempotently) the platform's "Your to-do" item (`accept_manager_invite`, with the address,
    role and the platform's invite page in `instructions`). The customer adds us on the platform, then
    presses Done on the item (`POST /v1/seo-autopilot/checklist/{itemId}/done`); it waits as `submitted`
    until our team accepts the invite. Chased on the to-do cadence. `422 platform_not_offered` for an
    unknown platform or one with no identity. Audit-logged.

    Args:
        brand_id (UUID):
        platform (StartSeoAutopilotAccessPlatform):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartSeoAutopilotAccessResponse201]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
        platform=platform,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    brand_id: UUID,
    platform: StartSeoAutopilotAccessPlatform,
    *,
    client: AuthenticatedClient | Client,
) -> Error | StartSeoAutopilotAccessResponse201 | None:
    """Start handing one platform to our team (opens its to-do item).

     Opens (idempotently) the platform's "Your to-do" item (`accept_manager_invite`, with the address,
    role and the platform's invite page in `instructions`). The customer adds us on the platform, then
    presses Done on the item (`POST /v1/seo-autopilot/checklist/{itemId}/done`); it waits as `submitted`
    until our team accepts the invite. Chased on the to-do cadence. `422 platform_not_offered` for an
    unknown platform or one with no identity. Audit-logged.

    Args:
        brand_id (UUID):
        platform (StartSeoAutopilotAccessPlatform):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartSeoAutopilotAccessResponse201
    """

    return (
        await asyncio_detailed(
            brand_id=brand_id,
            platform=platform,
            client=client,
        )
    ).parsed
