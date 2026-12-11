from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_link_plan_list import SeoLinkPlanList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    domain: str | Unset = UNSET,
    month: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["domain"] = domain

    params["month"] = month

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/link-plan",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoLinkPlanList | None:
    if response.status_code == 200:
        response_200 = SeoLinkPlanList.from_dict(response.json())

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
) -> Response[Error | SeoLinkPlanList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str | Unset = UNSET,
    month: str | Unset = UNSET,
) -> Response[Error | SeoLinkPlanList]:
    """The SEO Autopilot link plan for each of your domains.

     Needs `sites.view`. One entry per domain on the link plan: the month's budget of new referring
    domains, the hard cap it can never exceed (a share of the referring domains the site has now), why
    the number is what it is (`reason`), the target per keyword and every planned link with its target
    page, anchor, link type, follow attribute and the day it is scheduled for. The latest month unless
    `month` names another.

    Args:
        domain (str | Unset):
        month (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoLinkPlanList]
    """

    kwargs = _get_kwargs(
        domain=domain,
        month=month,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    domain: str | Unset = UNSET,
    month: str | Unset = UNSET,
) -> Error | SeoLinkPlanList | None:
    """The SEO Autopilot link plan for each of your domains.

     Needs `sites.view`. One entry per domain on the link plan: the month's budget of new referring
    domains, the hard cap it can never exceed (a share of the referring domains the site has now), why
    the number is what it is (`reason`), the target per keyword and every planned link with its target
    page, anchor, link type, follow attribute and the day it is scheduled for. The latest month unless
    `month` names another.

    Args:
        domain (str | Unset):
        month (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoLinkPlanList
    """

    return sync_detailed(
        client=client,
        domain=domain,
        month=month,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str | Unset = UNSET,
    month: str | Unset = UNSET,
) -> Response[Error | SeoLinkPlanList]:
    """The SEO Autopilot link plan for each of your domains.

     Needs `sites.view`. One entry per domain on the link plan: the month's budget of new referring
    domains, the hard cap it can never exceed (a share of the referring domains the site has now), why
    the number is what it is (`reason`), the target per keyword and every planned link with its target
    page, anchor, link type, follow attribute and the day it is scheduled for. The latest month unless
    `month` names another.

    Args:
        domain (str | Unset):
        month (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoLinkPlanList]
    """

    kwargs = _get_kwargs(
        domain=domain,
        month=month,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    domain: str | Unset = UNSET,
    month: str | Unset = UNSET,
) -> Error | SeoLinkPlanList | None:
    """The SEO Autopilot link plan for each of your domains.

     Needs `sites.view`. One entry per domain on the link plan: the month's budget of new referring
    domains, the hard cap it can never exceed (a share of the referring domains the site has now), why
    the number is what it is (`reason`), the target per keyword and every planned link with its target
    page, anchor, link type, follow attribute and the day it is scheduled for. The latest month unless
    `month` names another.

    Args:
        domain (str | Unset):
        month (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoLinkPlanList
    """

    return (
        await asyncio_detailed(
            client=client,
            domain=domain,
            month=month,
        )
    ).parsed
