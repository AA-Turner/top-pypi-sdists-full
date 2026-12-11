from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_brand import SeoAutopilotBrand
from ...models.seo_autopilot_brand_input import SeoAutopilotBrandInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoAutopilotBrandInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo-autopilot/brands",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotBrand | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotBrand.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = SeoAutopilotBrand.from_dict(response.json())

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
) -> Response[Error | SeoAutopilotBrand]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoAutopilotBrandInput,
) -> Response[Error | SeoAutopilotBrand]:
    """Create or update a brand, keyed by its website.

     Upserts the brand whose website matches (the website is normalised to `https://<domain>/`). `201`
    when created, `200` when updated. A field that fails validation is a `422` naming it. At most 50
    brands per organisation. Audit-logged. Nothing is bought here: listings and links follow the brand's
    paid plan.

    Args:
        body (SeoAutopilotBrandInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotBrand]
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
    body: SeoAutopilotBrandInput,
) -> Error | SeoAutopilotBrand | None:
    """Create or update a brand, keyed by its website.

     Upserts the brand whose website matches (the website is normalised to `https://<domain>/`). `201`
    when created, `200` when updated. A field that fails validation is a `422` naming it. At most 50
    brands per organisation. Audit-logged. Nothing is bought here: listings and links follow the brand's
    paid plan.

    Args:
        body (SeoAutopilotBrandInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotBrand
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoAutopilotBrandInput,
) -> Response[Error | SeoAutopilotBrand]:
    """Create or update a brand, keyed by its website.

     Upserts the brand whose website matches (the website is normalised to `https://<domain>/`). `201`
    when created, `200` when updated. A field that fails validation is a `422` naming it. At most 50
    brands per organisation. Audit-logged. Nothing is bought here: listings and links follow the brand's
    paid plan.

    Args:
        body (SeoAutopilotBrandInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotBrand]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SeoAutopilotBrandInput,
) -> Error | SeoAutopilotBrand | None:
    """Create or update a brand, keyed by its website.

     Upserts the brand whose website matches (the website is normalised to `https://<domain>/`). `201`
    when created, `200` when updated. A field that fails validation is a `422` naming it. At most 50
    brands per organisation. Audit-logged. Nothing is bought here: listings and links follow the brand's
    paid plan.

    Args:
        body (SeoAutopilotBrandInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotBrand
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
