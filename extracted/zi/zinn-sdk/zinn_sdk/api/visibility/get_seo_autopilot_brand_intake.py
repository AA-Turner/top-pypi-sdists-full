from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_brand_intake import SeoAutopilotBrandIntake
from ...types import Response


def _get_kwargs(
    brand_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/brands/{brand_id}/intake".format(
            brand_id=quote(str(brand_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotBrandIntake | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotBrandIntake.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotBrandIntake]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoAutopilotBrandIntake]:
    """The onboarding intake of a brand (what listing and review sites ask for).

     Every answer the listing and review sites ask for beyond the NAP (contact person, company type,
    logo, founding year, team size, long description, 3 client reference names, socials, highlights),
    each with `asked_by`: the sites that ask for it, read from the robot's own recipes. The NAP fields
    of the "Your business" form are reported too, so `complete` means the robot has everything it needs
    and `missing` lists what is not answered yet. Readable by any member; spends nothing. Our own house
    brands are a `404`.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotBrandIntake]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoAutopilotBrandIntake | None:
    """The onboarding intake of a brand (what listing and review sites ask for).

     Every answer the listing and review sites ask for beyond the NAP (contact person, company type,
    logo, founding year, team size, long description, 3 client reference names, socials, highlights),
    each with `asked_by`: the sites that ask for it, read from the robot's own recipes. The NAP fields
    of the "Your business" form are reported too, so `complete` means the robot has everything it needs
    and `missing` lists what is not answered yet. Readable by any member; spends nothing. Our own house
    brands are a `404`.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotBrandIntake
    """

    return sync_detailed(
        brand_id=brand_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoAutopilotBrandIntake]:
    """The onboarding intake of a brand (what listing and review sites ask for).

     Every answer the listing and review sites ask for beyond the NAP (contact person, company type,
    logo, founding year, team size, long description, 3 client reference names, socials, highlights),
    each with `asked_by`: the sites that ask for it, read from the robot's own recipes. The NAP fields
    of the "Your business" form are reported too, so `complete` means the robot has everything it needs
    and `missing` lists what is not answered yet. Readable by any member; spends nothing. Our own house
    brands are a `404`.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotBrandIntake]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoAutopilotBrandIntake | None:
    """The onboarding intake of a brand (what listing and review sites ask for).

     Every answer the listing and review sites ask for beyond the NAP (contact person, company type,
    logo, founding year, team size, long description, 3 client reference names, socials, highlights),
    each with `asked_by`: the sites that ask for it, read from the robot's own recipes. The NAP fields
    of the "Your business" form are reported too, so `complete` means the robot has everything it needs
    and `missing` lists what is not answered yet. Readable by any member; spends nothing. Our own house
    brands are a `404`.

    Args:
        brand_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotBrandIntake
    """

    return (
        await asyncio_detailed(
            brand_id=brand_id,
            client=client,
        )
    ).parsed
