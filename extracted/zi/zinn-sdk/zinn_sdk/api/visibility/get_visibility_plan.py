from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.visibility_plan import VisibilityPlan
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/plan",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | VisibilityPlan | None:
    if response.status_code == 200:
        response_200 = VisibilityPlan.from_dict(response.json())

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
) -> Response[Error | VisibilityPlan]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilityPlan]:
    """What visibility add-ons this organisation holds.

     Which visibility products the organisation has (`ai_visibility`, `reputation`, `onpage`,
    `product_data`, `rank`, `backlinks`, `keyword_research`, `competitors`, `domain_score` — see
    `VisibilityAuditKind`), how many external domains it may watch, how many it is using, how many
    products it may price-track, and the Zinn® credit balance an on-demand run would draw on.

    `from_plan` lists the products granted by the plan or a bundle rather than by a standalone add-on.
    An upsell surface must read it and say "included in your plan" instead of offering to sell a
    capability the customer already holds — a product is a switch you cannot hold twice, unlike the
    target allowance, which stacks.

    `credit_balance_micros` is the customer's own balance in USD micros. The response deliberately
    carries **no** figure for what a run costs Zinn® and no margin: that is on the admin surface only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityPlan]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | VisibilityPlan | None:
    """What visibility add-ons this organisation holds.

     Which visibility products the organisation has (`ai_visibility`, `reputation`, `onpage`,
    `product_data`, `rank`, `backlinks`, `keyword_research`, `competitors`, `domain_score` — see
    `VisibilityAuditKind`), how many external domains it may watch, how many it is using, how many
    products it may price-track, and the Zinn® credit balance an on-demand run would draw on.

    `from_plan` lists the products granted by the plan or a bundle rather than by a standalone add-on.
    An upsell surface must read it and say "included in your plan" instead of offering to sell a
    capability the customer already holds — a product is a switch you cannot hold twice, unlike the
    target allowance, which stacks.

    `credit_balance_micros` is the customer's own balance in USD micros. The response deliberately
    carries **no** figure for what a run costs Zinn® and no margin: that is on the admin surface only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityPlan
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilityPlan]:
    """What visibility add-ons this organisation holds.

     Which visibility products the organisation has (`ai_visibility`, `reputation`, `onpage`,
    `product_data`, `rank`, `backlinks`, `keyword_research`, `competitors`, `domain_score` — see
    `VisibilityAuditKind`), how many external domains it may watch, how many it is using, how many
    products it may price-track, and the Zinn® credit balance an on-demand run would draw on.

    `from_plan` lists the products granted by the plan or a bundle rather than by a standalone add-on.
    An upsell surface must read it and say "included in your plan" instead of offering to sell a
    capability the customer already holds — a product is a switch you cannot hold twice, unlike the
    target allowance, which stacks.

    `credit_balance_micros` is the customer's own balance in USD micros. The response deliberately
    carries **no** figure for what a run costs Zinn® and no margin: that is on the admin surface only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityPlan]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | VisibilityPlan | None:
    """What visibility add-ons this organisation holds.

     Which visibility products the organisation has (`ai_visibility`, `reputation`, `onpage`,
    `product_data`, `rank`, `backlinks`, `keyword_research`, `competitors`, `domain_score` — see
    `VisibilityAuditKind`), how many external domains it may watch, how many it is using, how many
    products it may price-track, and the Zinn® credit balance an on-demand run would draw on.

    `from_plan` lists the products granted by the plan or a bundle rather than by a standalone add-on.
    An upsell surface must read it and say "included in your plan" instead of offering to sell a
    capability the customer already holds — a product is a switch you cannot hold twice, unlike the
    target allowance, which stacks.

    `credit_balance_micros` is the customer's own balance in USD micros. The response deliberately
    carries **no** figure for what a run costs Zinn® and no margin: that is on the admin surface only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityPlan
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
