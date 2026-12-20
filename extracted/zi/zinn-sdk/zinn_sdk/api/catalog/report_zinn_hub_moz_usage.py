from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.report_zinn_hub_moz_usage_body import ReportZinnHubMozUsageBody
from ...models.report_zinn_hub_moz_usage_response_200 import ReportZinnHubMozUsageResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReportZinnHubMozUsageBody,
    x_partner_key: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Partner-Key"] = str(x_partner_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/zinnhub/moz-usage",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReportZinnHubMozUsageResponse200 | None:
    if response.status_code == 200:
        response_200 = ReportZinnHubMozUsageResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | ReportZinnHubMozUsageResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportZinnHubMozUsageBody,
    x_partner_key: str,
) -> Response[Error | ReportZinnHubMozUsageResponse200]:
    """Zinn Hub® reports the Moz rows it spent on one UTC day (shared-account attribution).

     One Moz account is shared by V1, V2, Zinn Hub® and launch. V2 counts its own rows; Zinn Hub® reports
    its day here so the staff report (`getMozVendorUsage`, `today_by_project`) and the runaway-day alert
    name who spent the account. An upsert per `(project, day)`: send the day's running total as often as
    you like, the last report wins. The project is the key's (`zinnhub`), never the body's. `day` is a
    UTC date from 35 days ago to today; `rows` is 0-1,200,000. Authenticated by the same `X-Partner-Key`
    as `listZinnHubSeoAutopilotOrders`; with no key configured the answer is `404 not_configured`.

    Args:
        x_partner_key (str):
        body (ReportZinnHubMozUsageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportZinnHubMozUsageResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_partner_key=x_partner_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReportZinnHubMozUsageBody,
    x_partner_key: str,
) -> Error | ReportZinnHubMozUsageResponse200 | None:
    """Zinn Hub® reports the Moz rows it spent on one UTC day (shared-account attribution).

     One Moz account is shared by V1, V2, Zinn Hub® and launch. V2 counts its own rows; Zinn Hub® reports
    its day here so the staff report (`getMozVendorUsage`, `today_by_project`) and the runaway-day alert
    name who spent the account. An upsert per `(project, day)`: send the day's running total as often as
    you like, the last report wins. The project is the key's (`zinnhub`), never the body's. `day` is a
    UTC date from 35 days ago to today; `rows` is 0-1,200,000. Authenticated by the same `X-Partner-Key`
    as `listZinnHubSeoAutopilotOrders`; with no key configured the answer is `404 not_configured`.

    Args:
        x_partner_key (str):
        body (ReportZinnHubMozUsageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportZinnHubMozUsageResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        x_partner_key=x_partner_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportZinnHubMozUsageBody,
    x_partner_key: str,
) -> Response[Error | ReportZinnHubMozUsageResponse200]:
    """Zinn Hub® reports the Moz rows it spent on one UTC day (shared-account attribution).

     One Moz account is shared by V1, V2, Zinn Hub® and launch. V2 counts its own rows; Zinn Hub® reports
    its day here so the staff report (`getMozVendorUsage`, `today_by_project`) and the runaway-day alert
    name who spent the account. An upsert per `(project, day)`: send the day's running total as often as
    you like, the last report wins. The project is the key's (`zinnhub`), never the body's. `day` is a
    UTC date from 35 days ago to today; `rows` is 0-1,200,000. Authenticated by the same `X-Partner-Key`
    as `listZinnHubSeoAutopilotOrders`; with no key configured the answer is `404 not_configured`.

    Args:
        x_partner_key (str):
        body (ReportZinnHubMozUsageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportZinnHubMozUsageResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_partner_key=x_partner_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReportZinnHubMozUsageBody,
    x_partner_key: str,
) -> Error | ReportZinnHubMozUsageResponse200 | None:
    """Zinn Hub® reports the Moz rows it spent on one UTC day (shared-account attribution).

     One Moz account is shared by V1, V2, Zinn Hub® and launch. V2 counts its own rows; Zinn Hub® reports
    its day here so the staff report (`getMozVendorUsage`, `today_by_project`) and the runaway-day alert
    name who spent the account. An upsert per `(project, day)`: send the day's running total as often as
    you like, the last report wins. The project is the key's (`zinnhub`), never the body's. `day` is a
    UTC date from 35 days ago to today; `rows` is 0-1,200,000. Authenticated by the same `X-Partner-Key`
    as `listZinnHubSeoAutopilotOrders`; with no key configured the answer is `404 not_configured`.

    Args:
        x_partner_key (str):
        body (ReportZinnHubMozUsageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportZinnHubMozUsageResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_partner_key=x_partner_key,
        )
    ).parsed
