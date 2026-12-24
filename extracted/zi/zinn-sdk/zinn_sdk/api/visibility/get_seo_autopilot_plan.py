from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_plan import SeoAutopilotPlan
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/plan",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotPlan | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotPlan.from_dict(response.json())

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
) -> Response[Error | SeoAutopilotPlan]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | SeoAutopilotPlan]:
    """The SEO Autopilot plans on sale and the plan this organisation pays for.

     `offers` lists the SEO Autopilot plans in the add-on catalogue that are on sale now, cheapest rank
    first. It is EMPTY until a priced catalogue row exists, and every upsell surface then shows nothing.
    `granted_plan` is the highest plan the organisation pays for today (null when none); `plans` lists
    each paid plan and the brand it pays for (one plan per brand); `subscriptions` are its brands' plan
    rows with their monthly link budget. Readable by any member; spends nothing.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotPlan]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | SeoAutopilotPlan | None:
    """The SEO Autopilot plans on sale and the plan this organisation pays for.

     `offers` lists the SEO Autopilot plans in the add-on catalogue that are on sale now, cheapest rank
    first. It is EMPTY until a priced catalogue row exists, and every upsell surface then shows nothing.
    `granted_plan` is the highest plan the organisation pays for today (null when none); `plans` lists
    each paid plan and the brand it pays for (one plan per brand); `subscriptions` are its brands' plan
    rows with their monthly link budget. Readable by any member; spends nothing.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotPlan
    """

    return sync_detailed(
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | SeoAutopilotPlan]:
    """The SEO Autopilot plans on sale and the plan this organisation pays for.

     `offers` lists the SEO Autopilot plans in the add-on catalogue that are on sale now, cheapest rank
    first. It is EMPTY until a priced catalogue row exists, and every upsell surface then shows nothing.
    `granted_plan` is the highest plan the organisation pays for today (null when none); `plans` lists
    each paid plan and the brand it pays for (one plan per brand); `subscriptions` are its brands' plan
    rows with their monthly link budget. Readable by any member; spends nothing.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotPlan]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | SeoAutopilotPlan | None:
    """The SEO Autopilot plans on sale and the plan this organisation pays for.

     `offers` lists the SEO Autopilot plans in the add-on catalogue that are on sale now, cheapest rank
    first. It is EMPTY until a priced catalogue row exists, and every upsell surface then shows nothing.
    `granted_plan` is the highest plan the organisation pays for today (null when none); `plans` lists
    each paid plan and the brand it pays for (one plan per brand); `subscriptions` are its brands' plan
    rows with their monthly link budget. Readable by any member; spends nothing.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotPlan
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
        )
    ).parsed
