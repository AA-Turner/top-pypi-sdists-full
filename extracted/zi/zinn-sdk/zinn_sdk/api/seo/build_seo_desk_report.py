from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.build_seo_desk_report_body import BuildSeoDeskReportBody
from ...models.build_seo_desk_report_response_202 import BuildSeoDeskReportResponse202
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    engagement_id: UUID,
    *,
    body: BuildSeoDeskReportBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-desk/clients/{engagement_id}/reports".format(
            engagement_id=quote(str(engagement_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BuildSeoDeskReportResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = BuildSeoDeskReportResponse202.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BuildSeoDeskReportResponse202 | Error]:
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
    body: BuildSeoDeskReportBody | Unset = UNSET,
) -> Response[BuildSeoDeskReportResponse202 | Error]:
    """Make a client's monthly report. Its rank checks are paid from your Zinn® credit.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Each tracked keyword is one rank check at the `rank_check` Zinn® credit price (the
    price in `price`); the total is taken from your credit when the build starts and refunded in full if
    the rank checks fail. Refused with `refusal.seoClients.outOfCredit` when your credit does not cover
    it (nothing is charged), and for a paused client or an account that is not active.

    Args:
        engagement_id (UUID):
        body (BuildSeoDeskReportBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BuildSeoDeskReportResponse202 | Error]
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
    body: BuildSeoDeskReportBody | Unset = UNSET,
) -> BuildSeoDeskReportResponse202 | Error | None:
    """Make a client's monthly report. Its rank checks are paid from your Zinn® credit.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Each tracked keyword is one rank check at the `rank_check` Zinn® credit price (the
    price in `price`); the total is taken from your credit when the build starts and refunded in full if
    the rank checks fail. Refused with `refusal.seoClients.outOfCredit` when your credit does not cover
    it (nothing is charged), and for a paused client or an account that is not active.

    Args:
        engagement_id (UUID):
        body (BuildSeoDeskReportBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BuildSeoDeskReportResponse202 | Error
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
    body: BuildSeoDeskReportBody | Unset = UNSET,
) -> Response[BuildSeoDeskReportResponse202 | Error]:
    """Make a client's monthly report. Its rank checks are paid from your Zinn® credit.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Each tracked keyword is one rank check at the `rank_check` Zinn® credit price (the
    price in `price`); the total is taken from your credit when the build starts and refunded in full if
    the rank checks fail. Refused with `refusal.seoClients.outOfCredit` when your credit does not cover
    it (nothing is charged), and for a paused client or an account that is not active.

    Args:
        engagement_id (UUID):
        body (BuildSeoDeskReportBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BuildSeoDeskReportResponse202 | Error]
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
    body: BuildSeoDeskReportBody | Unset = UNSET,
) -> BuildSeoDeskReportResponse202 | Error | None:
    """Make a client's monthly report. Its rank checks are paid from your Zinn® credit.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Each tracked keyword is one rank check at the `rank_check` Zinn® credit price (the
    price in `price`); the total is taken from your credit when the build starts and refunded in full if
    the rank checks fail. Refused with `refusal.seoClients.outOfCredit` when your credit does not cover
    it (nothing is charged), and for a paused client or an account that is not active.

    Args:
        engagement_id (UUID):
        body (BuildSeoDeskReportBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BuildSeoDeskReportResponse202 | Error
    """

    return (
        await asyncio_detailed(
            engagement_id=engagement_id,
            client=client,
            body=body,
        )
    ).parsed
