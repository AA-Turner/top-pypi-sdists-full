from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_ads_page_fix_body import CreateAdsPageFixBody
from ...models.create_ads_page_fix_response_202 import CreateAdsPageFixResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: CreateAdsPageFixBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/page-fixes".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateAdsPageFixResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = CreateAdsPageFixResponse202.from_dict(response.json())

        return response_202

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
) -> Response[CreateAdsPageFixResponse202 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsPageFixBody,
) -> Response[CreateAdsPageFixResponse202 | Error]:
    """Write the fix for one landing-page finding on a page hosted with us (za-210).

     Gated on `ads.manage`, audit-logged. For a landing-page finding whose page title, H1, meta
    description or button misses the ad group's words (`lp_intent`, `lp_competitor`, `lp_cta_wrong`) on
    a page FILE of a site this organisation hosts with us, a Temporal workflow reads the whole file
    (kept byte-exact as the Undo snapshot) and the AI writer proposes the text edits — charged on the
    one AI meter (BYO key, else AI credits) now, on this request. Nothing is written to the site until
    `approve`. Twice is once (the open fix for the same page is returned). 422 `pageFixNotHosted`,
    `pageFixNotEditable`, `pageFixNotAFile`, `pageFixNoWords`, `pageFixNotInGoodStanding`,
    `landingGoogleOnly`.

    Args:
        connection_id (UUID):
        body (CreateAdsPageFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsPageFixResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsPageFixBody,
) -> CreateAdsPageFixResponse202 | Error | None:
    """Write the fix for one landing-page finding on a page hosted with us (za-210).

     Gated on `ads.manage`, audit-logged. For a landing-page finding whose page title, H1, meta
    description or button misses the ad group's words (`lp_intent`, `lp_competitor`, `lp_cta_wrong`) on
    a page FILE of a site this organisation hosts with us, a Temporal workflow reads the whole file
    (kept byte-exact as the Undo snapshot) and the AI writer proposes the text edits — charged on the
    one AI meter (BYO key, else AI credits) now, on this request. Nothing is written to the site until
    `approve`. Twice is once (the open fix for the same page is returned). 422 `pageFixNotHosted`,
    `pageFixNotEditable`, `pageFixNotAFile`, `pageFixNoWords`, `pageFixNotInGoodStanding`,
    `landingGoogleOnly`.

    Args:
        connection_id (UUID):
        body (CreateAdsPageFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsPageFixResponse202 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsPageFixBody,
) -> Response[CreateAdsPageFixResponse202 | Error]:
    """Write the fix for one landing-page finding on a page hosted with us (za-210).

     Gated on `ads.manage`, audit-logged. For a landing-page finding whose page title, H1, meta
    description or button misses the ad group's words (`lp_intent`, `lp_competitor`, `lp_cta_wrong`) on
    a page FILE of a site this organisation hosts with us, a Temporal workflow reads the whole file
    (kept byte-exact as the Undo snapshot) and the AI writer proposes the text edits — charged on the
    one AI meter (BYO key, else AI credits) now, on this request. Nothing is written to the site until
    `approve`. Twice is once (the open fix for the same page is returned). 422 `pageFixNotHosted`,
    `pageFixNotEditable`, `pageFixNotAFile`, `pageFixNoWords`, `pageFixNotInGoodStanding`,
    `landingGoogleOnly`.

    Args:
        connection_id (UUID):
        body (CreateAdsPageFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsPageFixResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsPageFixBody,
) -> CreateAdsPageFixResponse202 | Error | None:
    """Write the fix for one landing-page finding on a page hosted with us (za-210).

     Gated on `ads.manage`, audit-logged. For a landing-page finding whose page title, H1, meta
    description or button misses the ad group's words (`lp_intent`, `lp_competitor`, `lp_cta_wrong`) on
    a page FILE of a site this organisation hosts with us, a Temporal workflow reads the whole file
    (kept byte-exact as the Undo snapshot) and the AI writer proposes the text edits — charged on the
    one AI meter (BYO key, else AI credits) now, on this request. Nothing is written to the site until
    `approve`. Twice is once (the open fix for the same page is returned). 422 `pageFixNotHosted`,
    `pageFixNotEditable`, `pageFixNotAFile`, `pageFixNoWords`, `pageFixNotInGoodStanding`,
    `landingGoogleOnly`.

    Args:
        connection_id (UUID):
        body (CreateAdsPageFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsPageFixResponse202 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
