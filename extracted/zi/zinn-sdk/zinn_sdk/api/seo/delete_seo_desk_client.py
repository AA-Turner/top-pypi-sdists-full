from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_seo_desk_client_response_200 import DeleteSeoDeskClientResponse200
from ...models.error import Error
from ...models.seo_client_delete_input import SeoClientDeleteInput
from ...types import Response


def _get_kwargs(
    engagement_id: UUID,
    *,
    body: SeoClientDeleteInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/seo-desk/clients/{engagement_id}".format(
            engagement_id=quote(str(engagement_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeleteSeoDeskClientResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DeleteSeoDeskClientResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeleteSeoDeskClientResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientDeleteInput,
) -> Response[DeleteSeoDeskClientResponse200 | Error]:
    """Delete a client from your desk, with its months and reports.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Type the client's name to confirm; audited.

    Args:
        engagement_id (UUID):
        body (SeoClientDeleteInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteSeoDeskClientResponse200 | Error]
    """

    kwargs = _get_kwargs(
        engagement_id=engagement_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientDeleteInput,
) -> DeleteSeoDeskClientResponse200 | Error | None:
    """Delete a client from your desk, with its months and reports.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Type the client's name to confirm; audited.

    Args:
        engagement_id (UUID):
        body (SeoClientDeleteInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteSeoDeskClientResponse200 | Error
    """

    return sync_detailed(
        engagement_id=engagement_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientDeleteInput,
) -> Response[DeleteSeoDeskClientResponse200 | Error]:
    """Delete a client from your desk, with its months and reports.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Type the client's name to confirm; audited.

    Args:
        engagement_id (UUID):
        body (SeoClientDeleteInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteSeoDeskClientResponse200 | Error]
    """

    kwargs = _get_kwargs(
        engagement_id=engagement_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientDeleteInput,
) -> DeleteSeoDeskClientResponse200 | Error | None:
    """Delete a client from your desk, with its months and reports.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Type the client's name to confirm; audited.

    Args:
        engagement_id (UUID):
        body (SeoClientDeleteInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteSeoDeskClientResponse200 | Error
    """

    return (
        await asyncio_detailed(
            engagement_id=engagement_id,
            client=client,
            body=body,
        )
    ).parsed
