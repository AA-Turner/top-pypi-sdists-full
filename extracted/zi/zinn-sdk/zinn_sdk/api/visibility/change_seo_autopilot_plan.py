from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.change_seo_autopilot_plan_body import ChangeSeoAutopilotPlanBody
from ...models.error import Error
from ...models.seo_autopilot_plan_bindings import SeoAutopilotPlanBindings
from ...types import Response


def _get_kwargs(
    purchase_id: UUID,
    *,
    body: ChangeSeoAutopilotPlanBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-autopilot/plans/{purchase_id}/change".format(
            purchase_id=quote(str(purchase_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotPlanBindings | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotPlanBindings.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotPlanBindings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChangeSeoAutopilotPlanBody,
) -> Response[Error | SeoAutopilotPlanBindings]:
    """Change a brand's SEO Autopilot plan from its next billing period.

     DAY-1117 (owner 2026-12-10): an upgrade or a downgrade always takes effect at the next billing
    period; the current month completes on the old plan. Charges nothing now: the new plan (`code`, an
    SEO Autopilot plan extra code) is billed at the renewal in the old plan's place and the brand moves
    to the new plan. Choosing the plan the purchase already has takes a scheduled change back. `409`
    when the plan cannot change (it no longer grants, the target does not suit the organisation's niche,
    or it is a custom budget); `404` for another organisation's purchase. Audit-logged.

    Args:
        purchase_id (UUID):
        body (ChangeSeoAutopilotPlanBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotPlanBindings]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChangeSeoAutopilotPlanBody,
) -> Error | SeoAutopilotPlanBindings | None:
    """Change a brand's SEO Autopilot plan from its next billing period.

     DAY-1117 (owner 2026-12-10): an upgrade or a downgrade always takes effect at the next billing
    period; the current month completes on the old plan. Charges nothing now: the new plan (`code`, an
    SEO Autopilot plan extra code) is billed at the renewal in the old plan's place and the brand moves
    to the new plan. Choosing the plan the purchase already has takes a scheduled change back. `409`
    when the plan cannot change (it no longer grants, the target does not suit the organisation's niche,
    or it is a custom budget); `404` for another organisation's purchase. Audit-logged.

    Args:
        purchase_id (UUID):
        body (ChangeSeoAutopilotPlanBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotPlanBindings
    """

    return sync_detailed(
        purchase_id=purchase_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChangeSeoAutopilotPlanBody,
) -> Response[Error | SeoAutopilotPlanBindings]:
    """Change a brand's SEO Autopilot plan from its next billing period.

     DAY-1117 (owner 2026-12-10): an upgrade or a downgrade always takes effect at the next billing
    period; the current month completes on the old plan. Charges nothing now: the new plan (`code`, an
    SEO Autopilot plan extra code) is billed at the renewal in the old plan's place and the brand moves
    to the new plan. Choosing the plan the purchase already has takes a scheduled change back. `409`
    when the plan cannot change (it no longer grants, the target does not suit the organisation's niche,
    or it is a custom budget); `404` for another organisation's purchase. Audit-logged.

    Args:
        purchase_id (UUID):
        body (ChangeSeoAutopilotPlanBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotPlanBindings]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChangeSeoAutopilotPlanBody,
) -> Error | SeoAutopilotPlanBindings | None:
    """Change a brand's SEO Autopilot plan from its next billing period.

     DAY-1117 (owner 2026-12-10): an upgrade or a downgrade always takes effect at the next billing
    period; the current month completes on the old plan. Charges nothing now: the new plan (`code`, an
    SEO Autopilot plan extra code) is billed at the renewal in the old plan's place and the brand moves
    to the new plan. Choosing the plan the purchase already has takes a scheduled change back. `409`
    when the plan cannot change (it no longer grants, the target does not suit the organisation's niche,
    or it is a custom budget); `404` for another organisation's purchase. Audit-logged.

    Args:
        purchase_id (UUID):
        body (ChangeSeoAutopilotPlanBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotPlanBindings
    """

    return (
        await asyncio_detailed(
            purchase_id=purchase_id,
            client=client,
            body=body,
        )
    ).parsed
