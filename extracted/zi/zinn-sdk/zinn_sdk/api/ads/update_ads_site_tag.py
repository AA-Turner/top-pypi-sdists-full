from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_site_tag import AdsSiteTag
from ...models.ads_site_tag_update import AdsSiteTagUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    tag_id: UUID,
    *,
    body: AdsSiteTagUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/site-tags/{tag_id}".format(
            tag_id=quote(str(tag_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsSiteTag | Error | None:
    if response.status_code == 200:
        response_200 = AdsSiteTag.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsSiteTag | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagUpdate,
) -> Response[AdsSiteTag | Error]:
    """Change a site tag (every install route follows within five minutes).

     Gated on `ads.manage`; audit-logged (`ads.site_tag_updated`). Only the fields sent change. `version`
    goes up by one and the cached script is dropped, so the snippet and the Shopify pixel serve the new
    settings within the edge lifetime (300 s). A GTM container already imported does not change:
    download and import it again.

    Args:
        tag_id (UUID):
        body (AdsSiteTagUpdate): The editable settings of a site tag (za-128, docs/1006 §84).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTag | Error]
    """

    kwargs = _get_kwargs(
        tag_id=tag_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagUpdate,
) -> AdsSiteTag | Error | None:
    """Change a site tag (every install route follows within five minutes).

     Gated on `ads.manage`; audit-logged (`ads.site_tag_updated`). Only the fields sent change. `version`
    goes up by one and the cached script is dropped, so the snippet and the Shopify pixel serve the new
    settings within the edge lifetime (300 s). A GTM container already imported does not change:
    download and import it again.

    Args:
        tag_id (UUID):
        body (AdsSiteTagUpdate): The editable settings of a site tag (za-128, docs/1006 §84).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTag | Error
    """

    return sync_detailed(
        tag_id=tag_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagUpdate,
) -> Response[AdsSiteTag | Error]:
    """Change a site tag (every install route follows within five minutes).

     Gated on `ads.manage`; audit-logged (`ads.site_tag_updated`). Only the fields sent change. `version`
    goes up by one and the cached script is dropped, so the snippet and the Shopify pixel serve the new
    settings within the edge lifetime (300 s). A GTM container already imported does not change:
    download and import it again.

    Args:
        tag_id (UUID):
        body (AdsSiteTagUpdate): The editable settings of a site tag (za-128, docs/1006 §84).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSiteTag | Error]
    """

    kwargs = _get_kwargs(
        tag_id=tag_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    tag_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSiteTagUpdate,
) -> AdsSiteTag | Error | None:
    """Change a site tag (every install route follows within five minutes).

     Gated on `ads.manage`; audit-logged (`ads.site_tag_updated`). Only the fields sent change. `version`
    goes up by one and the cached script is dropped, so the snippet and the Shopify pixel serve the new
    settings within the edge lifetime (300 s). A GTM container already imported does not change:
    download and import it again.

    Args:
        tag_id (UUID):
        body (AdsSiteTagUpdate): The editable settings of a site tag (za-128, docs/1006 §84).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSiteTag | Error
    """

    return (
        await asyncio_detailed(
            tag_id=tag_id,
            client=client,
            body=body,
        )
    ).parsed
